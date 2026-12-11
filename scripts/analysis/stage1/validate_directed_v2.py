from collections import defaultdict
import json
from common import ROOT
from analyze_trace import events

def main():
    symbols={}
    for line in (ROOT/'logs/stage1/directed_v2_symbols.txt').read_text().splitlines():
        p=line.split()
        if len(p)==4 and p[-1] in ('kernel_v2','nested_v2','reuse_v2_0','reuse_v2_1'):
            symbols[p[-1]]=(int(p[0],16),int(p[1],16))
    assert len(symbols)==4
    def region(pc,names):
        return any(symbols[n][0]<=pc<sum(symbols[n]) for n in names)
    results={}
    for case in 'GH':
        active=False; predictions={}; roi_requests=set(); ancestors=defaultdict(set); asm_ancestors=defaultdict(set)
        last_recovery=0; possible_reuses=set(); useful=0; recoveries=0; max_unresolved=0
        for e in events(ROOT/f'results/raw/stage1/directed_v2/{case}/enabled/events.jsonl.gz'):
            k=e['event']
            if k=='roi_marker':
                if e['phase']==1: active=True
                elif e['phase']==2: active=False
            elif k=='branch_predict':
                predictions[e['seq']]=(e['pc'],e['conditional'])
                if active and region(e['pc'],('kernel_v2','nested_v2')):
                    max_unresolved=max(max_unresolved,e['unresolved'])
            elif k=='branch_recovery' and active:
                pc,cond=predictions.get(e['seq'],(0,0))
                if region(pc,('kernel_v2','nested_v2')): last_recovery=e['event_id']; recoveries+=1
            elif k=='fetch_issue' and active:
                roi_requests.add(e['rid'])
                if last_recovery and region(e['vaddr'],('reuse_v2_0','reuse_v2_1')):
                    possible_reuses.add(e['rid'])
            elif k=='fetch_ancestor' and e['rid'] in roi_requests:
                pc,conditional=predictions.get(e['seq'],(0,0))
                if conditional and region(pc,('kernel_v2','nested_v2')): ancestors[e['rid']].add(pc)
                if conditional and region(pc,('nested_v2',)): asm_ancestors[e['rid']].add(pc)
            elif k=='fetch_final' and e['rid'] in possible_reuses and e['retired']>0:
                useful+=1
        max_distinct=max(map(len,ancestors.values()),default=0)
        results[case]={'max_distinct_conditional_ancestor_pcs':max_distinct,'max_unresolved_at_controlled_prediction':max_unresolved,
            'max_distinct_assembly_conditional_ancestors':max(map(len,asm_ancestors.values()),default=0),
            'controlled_roi_recoveries':recoveries,'useful_reuse_requests_after_recovery':useful}
    original=json.loads((ROOT/'results/processed/stage1/directed_behavior_checks.json').read_text())
    checks={k:v for k,v in original['checks'].items() if not k.startswith(('G_','H_'))}
    checks['G_v2_multiple_distinct_conditional_ancestors']=results['G']['max_distinct_assembly_conditional_ancestors']>=2 and results['G']['controlled_roi_recoveries']>0
    checks['H_v2_useful_reuse_after_recovery']=results['H']['useful_reuse_requests_after_recovery']>0
    output={'original_negative_checks_preserved':original['checks'],'checks':checks,'all_required_behaviors_observed':all(checks.values()),
            'v2_cases':results,'symbols':{n:{'address':a,'bytes':s} for n,(a,s) in symbols.items()}}
    (ROOT/'results/processed/stage1/directed_v2_validation.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps(output,indent=2))
    assert output['all_required_behaviors_observed'],'Directed v2 intent not observed; preserve negative findings'

if __name__=='__main__': main()
