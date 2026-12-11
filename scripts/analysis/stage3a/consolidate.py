"""Offline-only consolidation of the four authorized Stage 3A cases."""
from pathlib import Path
import argparse,csv,hashlib,importlib.util,json,re,time,zipfile
ROOT=Path(__file__).resolve().parents[3]
P=ROOT/'results/processed/stage3a';RAW=ROOT/'results/raw/stage3a'
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(path):return json.loads(path.read_text())
def write_new(path,text):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as f:f.write(text)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--started',type=float,required=True);args=parser.parse_args()
    spec=importlib.util.spec_from_file_location('stage3a_pilot',ROOT.parent/'stage3a_pilot.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    records=m.prior_attempts(P/'execution_safety',RAW);policy=m.read_budget_policy(P/'execution_safety')
    measurements=[];changes=[];validation=[];pairs={};hosts=[];reference_files=[];selected_folders=[]
    for label in m.LABELS:
        selected=m.successful_result(label)
        if selected is None:continue
        result_path,b=selected;a=load(ROOT/'results/processed/stage2c/runs'/(label+'.json'))
        old=ROOT/'results/raw/stage2c'/label;new=RAW/result_path.stem
        m.check_config(old/'config.ini',new/'config.ini')
        equal=a['outputs']==b['outputs'] and a['completed_useful_units_per_process']==b['completed_useful_units_per_process'] and a['roi']['user_instructions']==b['roi']['user_instructions']
        checks=dict(baseline_status=a['status']=='PASS',srrip_status=b['status']=='PASS',equal_work=equal,errors_empty=not b['errors'],routing_violations_zero=b['bank_routing_violations']==0,cache_crosschecks=len(b['cache_snapshot_crosschecks'])==6 and all(b['cache_snapshot_crosschecks'].values()),registered_before_warmup=b['registration_before_warmup'],original_owner_terminal_balance=b['ownership_terminal_balance']==b['ownership']['pending_at_shutdown'])
        assert all(checks.values()),(label,checks)
        validation.append(dict(case=label,checks=checks,outputs=b['outputs'],units_per_process=b['completed_useful_units_per_process'],scheduling=b['independent_scheduling'],ownership=b['ownership'],bank_counts=b['banks']['counts']))
        pairs[label]=(a,b);selected_folders.append(new)
        reference_files.append(dict(case=label,processed_path=str((ROOT/'results/processed/stage2c/runs'/(label+'.json')).relative_to(ROOT)),processed_sha256=sha(ROOT/'results/processed/stage2c/runs'/(label+'.json')),manifest_sha256=sha(old/'manifest.json')))
        for scope,field in [('roi','cycles'),('total_main','elapsed_cycles'),('end_to_end','elapsed_cycles')]:
            for policy_name,r in [('LRU',a),('SRRIP_FP_2bit',b)]:
                x=r[scope]
                row=dict(case=label,result_label=r['label'],condition=r['case']['condition'],mode=r['case']['mode'],policy=policy_name,scope=scope,cycles=x[field],o3_native_cycles=x['cycles'],instructions=x['instructions'],user_instructions=x['user_instructions'],kernel_instructions=x['kernel_instructions'],ipc=x['ipc'],cpi=x['cpi'],conditional_predictions=x['conditional_predictions'],conditional_control_mispredictions=x['conditional_control_mispredictions'],conditional_control_mpki=x['conditional_control_mpki'],equal_work=equal,useful_units_per_process=r['completed_useful_units_per_process'])
                for cache,name in [('l1icaches','l1i'),('l1dcaches','l1d'),('l2cache','l2')]:
                    q=x['cache_systemwide'][cache]
                    for key,value in [('accesses',q['overallAccesses']),('misses',q['overallMisses']),('replacements',q['replacements']),('mpki',q['miss_mpki'])]:row[name+'_'+key]=value
                measurements.append(row)
            delta=b[scope][field]-a[scope][field]
            changes.append(dict(case=label,scope=scope,difference_cycles=delta,relative_change=delta/a[scope][field],lru_cycles=a[scope][field],srrip_cycles=b[scope][field]))
        manifest=load(new/'manifest.json');host=(new/'host_time.txt').read_text();peak=re.search(r'Maximum resident set size \(kbytes\): (\d+)',host)
        hosts.append(dict(case=label,simulation_wall_seconds=manifest['host_seconds'],peak_rss_kib=int(peak[1]) if peak else None))
    interactions=[]
    for condition in ['C','D']:
        labels=[f'{condition}_i'+('32' if condition=='C' else '8')+'_'+mode+'_s11' for mode in ['P0M','P2']]
        if not all(label in pairs for label in labels):continue
        group=[r for label in labels for r in pairs[label]]
        assert len({json.dumps(r['outputs'],sort_keys=True) for r in group})==1 and len({r['completed_useful_units_per_process'] for r in group})==1,'Unequal work across interaction group'
        for scope,field in [('roi','cycles'),('total_main','elapsed_cycles'),('end_to_end','elapsed_cycles')]:
            l0,s0=pairs[labels[0]];l2,s2=pairs[labels[1]]
            lc=l2[scope][field]-l0[scope][field];sc=s2[scope][field]-s0[scope][field];interaction=sc-lc
            interactions.append(dict(condition=condition,scope=scope,lru_isolation_cycles=lc,lru_isolation_fraction=lc/l0[scope][field],srrip_isolation_cycles=sc,srrip_isolation_fraction=sc/s0[scope][field],interaction_cycles=interaction,interaction_normalized_to_lru_P0M=interaction/l0[scope][field],normalization_cycles=l0[scope][field]))
    failures=[dict(number=d['number'],case=d['label'],status=d['status'],error=d.get('error'),output=d['output'],replacement_of=d.get('replacement_of')) for d in records if d['status']!='PASS']
    complete=len(pairs)==4
    summary=dict(status='PASS' if complete else 'PARTIAL',successful_cases=list(pairs),successful_case_count=len(pairs),attempts_consumed=len(records),attempt_ceiling=policy['max_attempts'],preserved_failures=failures,measurements=measurements,relative_policy_changes=changes,isolation_interactions=interactions,validation=validation,reference_integrity=reference_files,host_costs=hosts,simulation_wall_seconds=sum(h['simulation_wall_seconds'] for h in hosts),maximum_rss_kib=max((h['peak_rss_kib'] or 0 for h in hosts),default=0),task_elapsed_seconds_before_packaging=time.monotonic()-args.started,scope='Two controlled workloads, two predictor modes, one input each; no independent statistical replications. System-wide cache counters. Conditional-control errors include target/BTB effects; no direction-only or causal wrong-path claim. SRRIP is two-bit frequency-priority, L1I only. IPC uses native O3 cycles, while main/end-to-end cost uses elapsed cycles. Logical predictor resets model no physical reset latency.')
    write_new(P/'consolidated_summary.json',json.dumps(summary,indent=2)+'\n')
    csvpath=P/'STAGE3A_COMPARISON.csv'
    if measurements:
        with csvpath.open('x',newline='') as f:w=csv.DictWriter(f,fieldnames=list(measurements[0]));w.writeheader();w.writerows(measurements)
    else:write_new(csvpath,'case,policy,scope,cycles\n')
    lines=['# Stage 3A controlled L1I replacement pilot','',f"**{summary['status']}**: {len(pairs)}/4 authorized cases validated. {len(records)}/5 persistent attempts consumed, including the preserved original KVM initialization failure. No retries beyond its explicitly authorized replacement.",'','## Processor comparison','', 'ROI is the sum of computation-marker intervals; main includes switching/synchronization. IPC is retired instructions divided by native O3 cycles. Main cycle costs use elapsed simulated cycles.','', '| Case | Policy | ROI cycles | Main cycles | ROI retired instructions | ROI IPC | Conditional-control MPKI |','|---|---|---:|---:|---:|---:|---:|']
    for label,(a,b) in pairs.items():
        for name,r in [('LRU',a),('SRRIP',b)]:
            q=r['roi'];lines.append(f"| {label} | {name} | {q['cycles']:,.0f} | {r['total_main']['elapsed_cycles']:,.0f} | {q['instructions']:,.0f} | {q['ipc']:.6f} | {q['conditional_control_mpki']:.6f} |")
    lines+=['','## Relative SRRIP versus LRU cycle changes','','| Case | ROI difference | ROI change | Main difference | Main change |','|---|---:|---:|---:|---:|']
    for label in pairs:
        x=next(x for x in changes if x['case']==label and x['scope']=='roi');y=next(x for x in changes if x['case']==label and x['scope']=='total_main');lines.append(f"| {label} | {x['difference_cycles']:+,.0f} | {100*x['relative_change']:+.4f}% | {y['difference_cycles']:+,.0f} | {100*y['relative_change']:+.4f}% |")
    for cache in ['l1i','l1d','l2']:
        lines+=['',f'## {cache.upper()} system-wide ROI counters','','| Case | Policy | Accesses | Misses | Replacements | Miss MPKI |','|---|---|---:|---:|---:|---:|']
        for row in measurements:
            if row['scope']!='roi':continue
            vals=[row[cache+'_'+k] for k in ['accesses','misses','replacements','mpki']]
            lines.append('| '+row['case']+' | '+row['policy']+' | '+' | '.join('unavailable' if x is None else f'{x:,.6f}' if i==3 else f'{x:,.0f}' for i,x in enumerate(vals))+' |')
    lines+=['','The comparison CSV additionally contains main and end-to-end IPC, retired/user/kernel instructions, predictor counters and all three cache levels. MPKI uses retired instructions in the stated measurement interval; cache statistics are not process-specific.','','## Predictor–replacement interaction','','I = (SRRIP P2 − SRRIP P0M) − (LRU P2 − LRU P0M). Normalization uses LRU/P0M cycles in the same interval. Positive I means a larger measured isolation overhead under SRRIP.','','| Workload | Interval | LRU isolation cycles (%) | SRRIP isolation cycles (%) | Interaction cycles | I / LRU P0M |','|---|---|---:|---:|---:|---:|']
    for x in interactions:lines.append(f"| {x['condition']} | {x['scope']} | {x['lru_isolation_cycles']:+,.0f} ({100*x['lru_isolation_fraction']:+.4f}%) | {x['srrip_isolation_cycles']:+,.0f} ({100*x['srrip_isolation_fraction']:+.4f}%) | {x['interaction_cycles']:+,.0f} | {100*x['interaction_normalized_to_lru_P0M']:+.4f}% |")
    lines+=['','## Validation and limits','','All selected cases are journal-confirmed PASS after configuration comparison and independent output/equal-work checks. Each requires both registrations before warm-up, scheduler evidence, original-owner lifecycle accounting, zero routing violations, balanced outstanding predictions, and all six native cache access/miss crosschecks. L1I uses RRIPRP/BRRIPRP with two-bit RRPV, btp=100 and hit_priority=false; L1D/L2 retain LRU. Checkpoints and the simulator executable are reused.','',summary['scope'],'','These are measured matched contrasts, not additive causal penalties. No detailed trace was collected; cache differences cannot establish wrong-path pollution or marginal causal cache cost. The preserved KVM initialization failure is excluded from experimental measurements. Failed and unavailable comparisons remain explicitly missing.','','## Resource expenditure and evidence','',f"Successful simulation wall time: {summary['simulation_wall_seconds']:.3f} s. Maximum simulator RSS: {summary['maximum_rss_kib']:,} KiB ({summary['maximum_rss_kib']/1024**2:.3f} GiB). Task elapsed before packaging: {summary['task_elapsed_seconds_before_packaging']:.3f} s. Simulation invocations retain 120 s limits, analyzer 20 s, complete pilot 150 s. No simulator rebuild, new checkpoint, download, installation or detailed trace.",'','The evidence ZIP contains all new processed runs, five-attempt policy and attempt journals, the consolidated CSV/summary/report, generated configuration/analyzer, pilot/test/analysis scripts, and selected raw configuration, statistics, scheduling, ownership and host-cost evidence. Large raw snapshots, executables, resources and checkpoints remain at their original local paths. Every ZIP input has a SHA-256 inventory.','', 'Preserved failures: '+json.dumps(failures,sort_keys=True)]
    report=ROOT/'reports/STAGE3A_REPORT.md';write_new(report,'\n'.join(lines)+'\n')
    zip_path=P/'STAGE3A_EVIDENCE.zip';assert not zip_path.exists(),'Refusing existing evidence ZIP'
    files=[p for p in P.rglob('*') if p.is_file() and p.suffix!='.zip' and p.name not in ['execution.lock','evidence_manifest.json']]
    files += [report,ROOT/'configs/experiments/stage3a/full_system.py',ROOT/'scripts/analysis/stage3a/analyze.py',Path(__file__).resolve(),ROOT.parent/'stage3a_pilot.py',ROOT.parent/'stage3a_safeguards_test.py']
    names=['manifest.json','console.log','config.ini','config.json','configuration.py','stats.txt','scheduler.txt','ownership.counts.json','banks.json','events.counts.json','host_time.txt','board.pc.com_1.device']
    for folder in selected_folders+[RAW/'C_i32_P0M_s11_SRRIP']:
        files += [folder/name for name in names if (folder/name).is_file()]
    files+=list((ROOT/'logs/stage3a').glob('*_analysis.log'))
    files=sorted(set(files));inventory=[]
    for p in files:
        arc=str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else 'pilot_scripts/'+p.name
        inventory.append(dict(archive_path=arc,source_path=str(p),bytes=p.stat().st_size,sha256=sha(p)))
    inventory_path=P/'evidence_manifest.json';write_new(inventory_path,json.dumps(dict(files=inventory,raw_large_artifacts_retained_outside_zip=True),indent=2)+'\n')
    with zipfile.ZipFile(zip_path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p,entry in zip(files,inventory):z.write(p,entry['archive_path'])
        z.write(inventory_path,str(inventory_path.relative_to(ROOT)))
    with zipfile.ZipFile(zip_path) as z:assert z.testzip() is None
    print(json.dumps(dict(status=summary['status'],successful_cases=list(pairs),attempts=len(records),simulation_wall_seconds=summary['simulation_wall_seconds'],max_rss_kib=summary['maximum_rss_kib'],interactions=interactions,changes=changes,zip_path=str(zip_path),zip_bytes=zip_path.stat().st_size,task_elapsed_seconds=time.monotonic()-args.started),indent=2))
if __name__=='__main__':main()

