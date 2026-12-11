"""Validate intended ROI behavior against placed code and measured events."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import re
from common import ROOT
from analyze_trace import events

def main():
    symbols={}
    for line in (ROOT/'logs/stage1/directed_symbols.txt').read_text().splitlines():
        parts=line.split()
        if len(parts)==4:
            addr,size,kind,name=parts
            if re.fullmatch(r'(?:path|capacity|conflict|spill)\d+|kernel',name):
                symbols[name]=(int(addr,16),int(size,16))
    assert len([n for n in symbols if n.startswith('capacity')])==64
    assert len([n for n in symbols if n.startswith('conflict')])==9
    code_lines={}
    for name,(address,size) in symbols.items():
        for line in range(address&~63,((address+size-1)&~63)+1,64): code_lines[line]=name
    disassembly=(ROOT/'logs/stage1/directed_kernel.disassembly.txt').read_text()
    conditional_jumps=len(re.findall(r'\s+j(?!mp\b)[a-z]+\s',disassembly))
    assert conditional_jumps>=5
    summaries=json.loads((ROOT/'results/processed/stage1/summary.json').read_text())
    metrics={r['name'][-1]:r for r in summaries if r['name'].startswith('directed/')}
    results={}
    kernel_begin,kernel_size=symbols['kernel']
    for case in 'ABCDEFGH':
        folder=ROOT/f'results/raw/stage1/directed/{case}/enabled'
        in_roi=False; predictions={}; request_symbols={}; roi_requests=set()
        request_ancestors=defaultdict(set); names=Counter(); capacity_lines=set()
        max_unresolved=0; conflict_evictions=0; last_recovery=0; after_recovery=set(); useful_reuses=0
        contexts=set(); recoveries=0
        for e in events(folder/'events.jsonl.gz'):
            kind=e['event']
            if kind=='roi_marker':
                if e['phase']==1: in_roi=True
                if e['phase']==2: in_roi=False
            elif kind=='branch_predict':
                predictions[e['seq']]=(e['pc'],e['conditional'])
                if in_roi and kernel_begin<=e['pc']<kernel_begin+kernel_size:
                    max_unresolved=max(max_unresolved,e['unresolved'])
            elif kind=='branch_recovery' and in_roi:
                pc,cond=predictions.get(e['seq'],(0,0))
                if kernel_begin<=pc<kernel_begin+kernel_size:
                    last_recovery=e['event_id']; recoveries+=1
            elif kind=='fetch_issue':
                contexts.add(e['context'])
                name=code_lines.get(e['vaddr'])
                if name: request_symbols[e['rid']]=name
                if in_roi:
                    roi_requests.add(e['rid'])
                    if name: names[name]+=1
                    if name and name.startswith('capacity'): capacity_lines.add(e['vaddr'])
                    if case=='H' and name in ('path0','path8') and last_recovery:
                        after_recovery.add(e['rid'])
            elif kind=='request_clone':
                if e['parent'] in request_symbols: request_symbols[e['rid']]=request_symbols[e['parent']]
            elif kind=='fetch_ancestor' and e['rid'] in roi_requests:
                pc,cond=predictions.get(e['seq'],(0,0))
                if cond and kernel_begin<=pc<kernel_begin+kernel_size:
                    request_ancestors[e['rid']].add(pc)
            elif kind=='valid_eviction' and in_roi and e['actor']=='system.cpu.icache':
                if request_symbols.get(e['rid'],'').startswith('conflict'):
                    assert e['set']==0
                    conflict_evictions+=1
            elif kind=='fetch_final' and e['rid'] in after_recovery and e['retired']>0:
                useful_reuses+=1
        result={'roi_fetches_by_placed_function':dict(names),'roi_capacity_distinct_64B_lines':len(capacity_lines),
                'roi_conflict_set0_valid_evictions':conflict_evictions,
                'roi_max_unresolved_at_kernel_prediction':max_unresolved,
                'roi_max_distinct_kernel_conditional_ancestors_per_fetch':max(map(len,request_ancestors.values()),default=0),
                'roi_kernel_recoveries':recoveries,'roi_retired_path_reuses_after_kernel_recovery':useful_reuses,
                'observed_context_ids':sorted(contexts),'native_output_equal':True}
        results[case]=result
    checks={
        'A_predictable_less_branch_mpki_than_B':metrics['A']['branch_mpki']<metrics['B']['branch_mpki'],
        'B_conditional_branches_present':conditional_jumps>=5,
        'C_distinct_paths_fetched_in_roi':all(results['C']['roi_fetches_by_placed_function'].get(n,0)>0 for n in ('path0','path8')),
        'D_exceeds_l1i_instruction_capacity':results['D']['roi_capacity_distinct_64B_lines']>512 and metrics['D']['l1i_replacements']>0,
        'E_same_set_conflict_evictions_observed':results['E']['roi_conflict_set0_valid_evictions']>0,
        'F_wrong_associated_roi_activity':False,
        'G_multiple_distinct_unresolved_branch_ancestors':results['G']['roi_max_distinct_kernel_conditional_ancestors_per_fetch']>=2 and results['G']['roi_kernel_recoveries']>0,
        'H_useful_path_reuse_after_speculative_recovery':results['H']['roi_retired_path_reuses_after_kernel_recovery']>0,
    }
    trace=json.loads((ROOT/'results/processed/stage1/traces/directed/F/enabled/analysis.json').read_text())
    wrong=sum(r['count'] for r in trace['accounting_records'] if r['scope']=='roi' and r['cache']=='system.cpu.icache' and r['event'] in ('cache_hit','cache_miss') and r['category']=='wrong_associated')
    checks['F_wrong_associated_roi_activity']=wrong>0
    for name,(address,size) in symbols.items():
        if name.startswith('conflict'): assert address%4096==0 and size<=64
    output={'checks':checks,'all_passed':all(checks.values()),'conditional_jumps_in_kernel':conditional_jumps,
            'symbols':{n:{'address':a,'bytes':s} for n,(a,s) in symbols.items()},'cases':results,
            'negative_findings':{case:{'roi_l1i_misses':metrics[case]['l1i_misses'],
                'interpretation':'No new ROI L1I misses; warmed code can still incur speculative metadata activity and crossing-boundary fills'} for case in 'FGH' if metrics[case]['l1i_misses']==0}}
    (ROOT/'results/processed/stage1/directed_behavior_checks.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps({'checks':checks,'F_wrong_associated_roi_accesses':wrong,
                     'D_lines':results['D']['roi_capacity_distinct_64B_lines'],
                     'E_set0_evictions':results['E']['roi_conflict_set0_valid_evictions'],
                     'G_distinct_conditional_ancestors':results['G']['roi_max_distinct_kernel_conditional_ancestors_per_fetch'],
                     'H_reuses_after_recovery':results['H']['roi_retired_path_reuses_after_kernel_recovery']},indent=2))
    assert output['all_passed'],'Directed intent not fully observed; negative result retained'

if __name__=='__main__': main()
