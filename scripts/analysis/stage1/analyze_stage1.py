import csv
import hashlib
import json
from pathlib import Path
import re
import traceback
from common import ROOT,read_stats
from analyze_trace import analyze
from validate_equivalence import compatible_counts

OUT=ROOT/'results/processed/stage1'
CODE=hashlib.sha256(b''.join((Path(__file__).parent/f).read_bytes() for f in ('analyze_trace.py','model.py'))).hexdigest()
def load(p): return json.loads(Path(p).read_text())
def trace_analysis(folder):
    relative=folder.relative_to(ROOT/'results/raw/stage1')
    target=OUT/'traces'/relative/'analysis.json'
    manifest=load(folder/'manifest.json')
    if target.exists():
        result=load(target)
        if result.get('analysis_code_sha256')==CODE and result.get('trace_sha256')==manifest['trace_sha256']: return result
    result=analyze(folder)
    result['analysis_code_sha256']=CODE
    result['trace_sha256']=manifest['trace_sha256']
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(result,indent=2)+'\n')
    return result

def metrics(folder,stats,scope,registered):
    m=load(folder/'manifest.json')
    instructions=stats['simInsts']; cycles=stats['system.cpu.numCycles']
    assert instructions>0 and cycles>0
    row={'name':m['name'],'variant':m['variant'],'measurement':scope,
         'retired_instructions':instructions,'cycles':cycles,'ipc':instructions/cycles,
         'branch_mispredictions':stats['system.cpu.branchPred.mispredicted_0::total'],
         'committed_branches':stats['system.cpu.branchPred.committed_0::total'],
         'host_wall_seconds':m['host_wall_seconds'],'trace_bytes':m.get('trace_uncompressed_bytes',0),
         'trace_gzip_bytes':m.get('trace_compressed_bytes',0)}
    row['branch_mpki']=1000*row['branch_mispredictions']/instructions
    suppressed=[]
    def count(key):
        if key in stats: return stats[key]
        # The release explicitly marks these additive count formulas nozero.
        # Registration is independently established by another dump in this run.
        assert key in registered and any(key.endswith(suffix) for suffix in
            ('.overallHits::total','.overallMisses::total','.overallAccesses::total')),('Unavailable count',key)
        suppressed.append(key)
        return 0
    for label,cache in [('l1i','system.cpu.icache'),('l1d','system.cpu.dcache'),('l2','system.l2')]:
        row[label+'_misses']=count(cache+'.overallMisses::total')
        row[label+'_mpki']=1000*row[label+'_misses']/instructions
        row[label+'_replacements']=stats[cache+'.replacements']
        assert count(cache+'.overallHits::total')+row[label+'_misses']==count(cache+'.overallAccesses::total')
    row['zero_suppressed_registered_count_keys']=suppressed
    countsfile=folder/'events.counts.json'
    row['whole_run_distinct_committed_64B_lines']=load(countsfile)['counts'].get('cpu/committed_code_line') if countsfile.exists() else None
    return row

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    rows=[]; checks=[]; event_rows=[]; traces=[]; failures=[]; directed={}
    for manifest in sorted((ROOT/'results/raw/stage1').glob('**/manifest.json')):
        folder=manifest.parent; m=load(manifest)
        if m.get('simulator_exit')!=0:
            failures.append({'directory':str(folder.relative_to(ROOT)),'kind':'simulator_attempt','exit':m.get('simulator_exit')})
            continue
        blocks=read_stats(folder/'stats.txt')
        roi=m['measurement']=='ROI'
        if roi: assert len(blocks)==3,(m['name'],len(blocks))
        stats=blocks[1] if roi else blocks[-1]
        row=metrics(folder,stats,'ROI' if roi else 'whole_program',set().union(*blocks))
        analysis=None
        if (folder/'events.jsonl.gz').exists():
            try:
                analysis=trace_analysis(folder)
                traces.append({'name':m['name'],'variant':m['variant'],'directory':str(folder.relative_to(ROOT)),
                    **{k:analysis[k] for k in ('events','fetch_requests','l1i_coverage_fraction','l1i_ambiguous_fraction','branch_populations','resolution_latency_ticks','resolution_latency_roi_ticks','feedback_to_next_fetch_request_ticks','executed_misprediction_types','shadow','effects_by_resolution','metadata_value_activity','wrong_fill_later_useful_hit_events','wrong_fill_later_useful_unique_lines','wrong_victim_later_miss_events','roi_boundaries')}})
                event_rows.extend(dict(r,name=m['name'],variant=m['variant']) for r in analysis['accounting_records'])
                # These fields are additive counts; ratios from different dumps are never added for metrics.
                summed={k:sum(b.get(k,0) or 0 for b in blocks) for k in set().union(*blocks)}
                checks+=compatible_counts(folder,summed,analysis=analysis)
                if roi: checks+=compatible_counts(folder,stats,scope='roi',analysis=analysis)
                assert analysis['committed_bad_predictions_observed']==summed['system.cpu.branchPred.mispredicted_0::total'],('committed bad prediction reconciliation',m['name'],analysis['committed_bad_predictions_observed'],summed['system.cpu.branchPred.mispredicted_0::total'])
                row['l1i_attribution_coverage_whole_run']=analysis['l1i_coverage_fraction']
                row['max_unresolved_branches_whole_run']=analysis['branch_populations']['max_observed_unresolved']
            except Exception as e:
                failures.append({'directory':str(folder.relative_to(ROOT)),'kind':'trace_accounting','error':str(e),'traceback':traceback.format_exc()})
        if m['name'].startswith('directed/'):
            case=m['name'][-1]
            actual=(folder/'workload.stdout').read_bytes()
            expected=(ROOT/f'logs/stage1/native/{case}.txt').read_bytes()
            assert actual==expected,('directed native output mismatch',case)
            directed[case]={'native_output_equal':True,'stats_dumps':len(blocks),'metrics':row,
                            'roi_boundaries':analysis.get('roi_boundaries') if analysis else None}
        elif m['name'].startswith('directed_v2/'):
            case=m['name'][-1]
            assert (folder/'workload.stdout').read_bytes()==(ROOT/f'logs/stage1/native/{case}_v2.txt').read_bytes()
            directed[case+'_v2']={'native_output_equal':True,'stats_dumps':len(blocks),'metrics':row,
                                'roi_boundaries':analysis.get('roi_boundaries') if analysis else None}
        elif m['name'].startswith('applications/'):
            name=m['name'].split('/')[-1]
            assert (folder/'workload.stdout').read_bytes()==(ROOT/f'logs/stage1/native/{name}.stdout').read_bytes(),('application output mismatch',name)
            assert (folder/'workload.stderr').read_bytes()==(ROOT/f'logs/stage1/native/{name}.stderr').read_bytes(),('application stderr mismatch',name)
            checks+=compatible_counts(folder,stats)
            row['native_output_equal']=True
        rows.append(row)
        print('Analyzed',m['name'],m['variant'],flush=True)
    (OUT/'summary.json').write_text(json.dumps(rows,indent=2)+'\n')
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with (OUT/'summary.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(rows)
    if event_rows:
        with (OUT/'event_accounting.csv').open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(event_rows[0])); writer.writeheader(); writer.writerows(event_rows)
    (OUT/'trace_summary.json').write_text(json.dumps(traces,indent=2)+'\n')
    (OUT/'directed_validation.json').write_text(json.dumps(directed,indent=2)+'\n')
    (OUT/'accounting_checks.json').write_text(json.dumps(checks,indent=2)+'\n')
    (OUT/'attempts_and_failures.json').write_text(json.dumps(failures,indent=2)+'\n')
    badchecks=[c for c in checks if not c['equal']]
    assert not badchecks,('Native/observer accounting mismatch',badchecks[:5])
    assert not any(f['kind']=='trace_accounting' for f in failures), 'Trace accounting failures preserved in attempts_and_failures.json'
    print('Finished:',len(rows),'successful runs;',len(checks),'native accounting checks;',len(failures),'preserved failed attempts')

if __name__=='__main__': main()
