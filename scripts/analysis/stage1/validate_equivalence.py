import json
from pathlib import Path
import re
from common import ROOT,read_stats,architecture,differences

def compatible_counts(folder,stats,scope='whole',analysis=None):
    observer=json.loads((folder/'events.counts.json').read_text())['counts']
    checks=[]
    for cache in ('system.cpu.icache','system.cpu.dcache','system.l2'):
        for kind,field in [('cache_hit','hits'),('cache_miss','misses')]:
            native=sum(v for k,v in stats.items() if re.fullmatch(re.escape(cache)+r'\.[^.]+\.'+field+r'::total',k))
            if scope=='whole': measured=observer.get(cache+'/'+kind,0)
            else: measured=sum(r['count'] for r in analysis['accounting_records'] if r['scope']=='roi' and r['cache']==cache and r['event']==kind)
            checks.append({'scope':scope,'cache':cache,'event':kind,'native_all_commands':native,'observer':measured,'equal':native==measured})
        native=stats[cache+'.replacements']
        if scope=='whole': measured=observer.get(cache+'/valid_eviction',0)
        else: measured=sum(r['count'] for r in analysis['accounting_records'] if r['scope']=='roi' and r['cache']==cache and r['event']=='valid_eviction')
        checks.append({'scope':scope,'cache':cache,'event':'valid_eviction','native':native,'observer':measured,'equal':native==measured})
    if scope=='whole':
        native=stats['system.cpu.branchPred.committed_0::total']
        checks.append({'scope':scope,'event':'branch_commit','native':native,'observer':observer['cpu/branch_commit'],'equal':native==observer['cpu/branch_commit']})
        for cache in ('system.cpu.icache','system.cpu.dcache','system.l2'):
            inserts=observer.get(cache+'/valid_eviction',0)+observer.get(cache+'/invalid_allocation',0)
            resets=observer.get(cache+'.tags/metadata_reset',0)
            checks.append({'scope':scope,'cache':cache,'event':'allocations_vs_metadata_reset','allocations':inserts,'metadata_resets':resets,'equal':inserts==resets})
        misses=observer.get('system.cpu.icache/cache_miss',0)
        targets=observer.get('system.cpu.icache/mshr_allocate',0)+observer.get('system.cpu.icache/mshr_merge',0)
        checks.append({'scope':scope,'event':'l1i_miss_targets','misses':misses,'allocations_plus_merges':targets,'equal':misses==targets})
    return checks

def main():
    rows=[]; accounting=[]
    for name in ('branch','cache8','cache128','cache2048'):
        base=ROOT/'results/raw/stage1/equivalence'/name
        reference=read_stats(base/'reference/stats.txt')[-1]
        output=re.findall(r'STAGE0_(?:BRANCH|CACHE)[^\n]*',(base/'reference/console.log').read_text())
        oldname={'branch':'C_branch','cache8':'D_cache_8KiB','cache128':'D_cache_128KiB','cache2048':'D_cache_2MiB'}[name]
        preserved=read_stats(ROOT/'results/raw/stage0'/oldname/'stats.txt')[-1]
        old_diff=differences(architecture(preserved),architecture(reference))
        assert not old_diff,('reference changed from Stage 0',name,old_diff)
        for variant in ('disabled','aggregate','enabled'):
            folder=base/variant
            measured=read_stats(folder/'stats.txt')[-1]
            diff=differences(architecture(reference),architecture(measured))
            actual_output=re.findall(r'STAGE0_(?:BRANCH|CACHE)[^\n]*',(folder/'console.log').read_text())
            row={'workload':name,'variant':variant,'compared_counters':len(architecture(reference)),
                 'differences':diff,'outputs_equal':output==actual_output,'equal':not diff and output==actual_output}
            rows.append(row)
            if variant!='disabled': accounting+=compatible_counts(folder,measured)
    result={'comparisons':rows,'accounting':accounting,'all_equal':all(r['equal'] for r in rows),
            'accounting_passed':all(r['equal'] for r in accounting)}
    (ROOT/'results/processed/stage1/equivalence.json').write_text(json.dumps(result,indent=2)+'\n')
    assert result['all_equal'],[r for r in rows if not r['equal']]
    assert result['accounting_passed'],[r for r in accounting if not r['equal']]
    print('PASS:',len(rows),'architectural equivalence comparisons;',len(accounting),'native accounting checks')

if __name__=='__main__': main()
