"""Revalidate existing Stage 1 request provenance on selected FS traces.

Only actor-name adaptation is applied; raw evidence is not changed. The existing
ordering, partition, MSHR and timestamp-LRU checks remain intact.
"""
from pathlib import Path
from collections import Counter,defaultdict
import argparse,csv,gzip,hashlib,json,statistics,sys,tempfile,time
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts/analysis/stage1'))
import analyze_trace
from model import classify

def actor(s):
    for old,new in [('board.cache_hierarchy.l1icaches','system.cpu.icache'),('board.cache_hierarchy.l1dcaches','system.cpu.dcache'),('board.cache_hierarchy.l2cache','system.l2')]:s=s.replace(old,new)
    return s

def main():
    parser=argparse.ArgumentParser();parser.add_argument('label');args=parser.parse_args();start=time.monotonic()
    folder=ROOT/'results/raw/stage2c'/args.label;trace=folder/'events.jsonl.gz';out=ROOT/'results/processed/stage2c/traces';out.mkdir(exist_ok=True,parents=True)
    def stream(ignored=None):
        with gzip.open(trace,'rt') as f:
            for line in f:
                e=json.loads(line);e['actor']=actor(e['actor']);yield e
    aggregate=json.loads((folder/'events.counts.json').read_text());aggregate['counts']={actor(k):v for k,v in aggregate['counts'].items()}
    analyze_trace.events=stream
    try:
        with tempfile.TemporaryDirectory(prefix='fs-stage1-view-') as tmp:
            p=Path(tmp);(p/'events.counts.json').write_text(json.dumps(aggregate));result=analyze_trace.analyze(p)
        (out/(args.label+'_provenance.json')).write_text(json.dumps(result,indent=2))
        if result['shadow']['mismatches']:raise RuntimeError('FS timestamp-LRU revalidation mismatches: '+str(result['shadow']))
    except Exception as e:
        (out/(args.label+'_provenance_failure.json')).write_text(json.dumps(dict(status='FAIL',error=repr(e),actor_adaptation_only=True),indent=2));raise
    owner={};last=0;reset_events=[]
    with gzip.open(folder/'ownership.tsv.gz','rt') as f:
        for row in csv.DictReader(f,delimiter='\t'):
            if row['event']!='predict':continue
            sn=int(row['seq']);d=int(row['domain']);owner[sn]=d
            if d in [1,2] and d!=last:
                if last:reset_events.append(dict(tick=int(row['tick']),seq=sn,old=last,new=d,pc=int(row['pc']),cr3=int(row['cr3'])))
                last=d
    predictions={};resolved={};committed=set();boundaries={};parents={};issued={};final={};ancestry=defaultdict(set);bad=set();squashes=defaultdict(list);merges=[]
    for e in stream():
        k=e['event']
        if k=='branch_predict':assert e['seq'] in owner;predictions[e['seq']]=e
        elif k=='branch_resolve':resolved[e['seq']]=e;bad.update([e['seq']] if e['bad'] else [])
        elif k=='branch_commit':committed.add(e['seq'])
        elif k=='branch_recovery':bad.add(e['seq'])
        elif k=='roi_marker':boundaries[e['phase']]=e
        elif k in ['request_create','request_clone']:parents[e['rid']]=e.get('parent',0)
        elif k=='fetch_issue':issued[e['rid']]=e
        elif k=='fetch_final':final[e['rid']]=e
        elif k=='fetch_ancestor':ancestry[e['rid']].add(e['seq'])
        elif k=='fetch_squash':squashes[e['seq']].append(e)
        elif k=='mshr_merge' and e['actor']=='system.cpu.icache':merges.append((e['rid'],e['leader']))
    begin=boundaries[1]['event_id'];end=boundaries[2]['event_id'];counts=Counter();latencies=defaultdict(list)
    windows=json.loads((ROOT/'results/processed/stage2c/runs'/(args.label+'.json')).read_text())['post_transition_windows'];window_counts=defaultdict(Counter)
    case=json.loads((folder/'manifest.json').read_text())['case'];unit_pcs=set(json.loads((ROOT/'results/processed/stage2c/workload_build.json').read_text())['geometries'][case['condition']]['conditional_branch_pcs'])
    for sn,p in predictions.items():
        if not begin<=p['event_id']<=end:continue
        d=owner[sn];base='owner'+str(d)+'/'
        if p['conditional']:counts[base+'conditional_predictions']+=1
        if sn not in resolved:counts[base+'no_resolution_at_exit']+=1;continue
        e=resolved[sn];latencies[base+'prediction_to_resolution_ticks'].append(e['tick']-p['tick'])
        if p['conditional']:
            for w in windows:
                if w['begin_tick']<=p['tick']<=w['end_tick']:
                    key=(w['domain'],w['turn'],w['window']);wc=window_counts[key];wc[base+'resolved_conditional']+=1;wc[base+'direction_errors']+=p['direction']!=e['taken']
                    if sn in committed:
                        wc[base+'committed_conditional']+=1;wc[base+'committed_direction_errors']+=p['direction']!=e['taken']
                    if p['pc'] in unit_pcs:wc[base+'unit_resolved_conditional']+=1;wc[base+'unit_direction_errors']+=p['direction']!=e['taken']
            if p['pc'] in unit_pcs:
                counts[base+'unit_executed_conditional']+=1;counts[base+'unit_executed_direction_errors']+=p['direction']!=e['taken']
                if sn in committed:
                    counts[base+'unit_committed_conditional']+=1;counts[base+'unit_committed_direction_errors']+=p['direction']!=e['taken']
            counts[base+'executed_conditional']+=1
            wrong=p['direction']!=e['taken'];counts[base+'executed_direction_errors']+=wrong
            if sn in committed:
                counts[base+'committed_conditional']+=1;counts[base+'committed_direction_errors']+=wrong
        if p['taken'] and e['taken'] and p['target']!=e['target']:counts[base+'taken_target_address_errors']+=1
        if e['taken'] and not p['btb_hit']:counts[base+'taken_without_btb_hit']+=1
    roots={}
    def origin(rid):
        if rid in roots:return roots[rid]
        initial=rid
        while rid and rid not in issued:rid=parents.get(rid,0)
        roots[initial]=rid;return rid
    merged={origin(rid) for pair in merges for rid in pair};effects=Counter();examples=[]
    for e in stream():
        if e['actor']!='system.cpu.icache' or e['event'] not in ['fill','valid_eviction']:continue
        rid=origin(e['rid'])
        if not rid or rid in merged or classify(final.get(rid),ancestry[rid],resolved,committed,bad)!='wrong_associated':continue
        scope='main' if begin<=e['event_id']<=end else 'outside_main'
        effects[scope+'/eligible_nonmerged_wrong_associated_'+e['event']]+=1
        hits=[s for sn in ancestry[rid]&bad for s in squashes[sn] if issued[rid]['event_id']<s['event_id']<e['event_id']]
        if hits:
            effects[scope+'/'+e['event']+'_after_matching_fetch_squash']+=1
            if len(examples)<8:examples.append(dict(event=e,boundary=hits[0],request_issue=issued[rid]))
    banks=json.loads((folder/'banks.json').read_text());reset_check=None
    if banks['mode']=='P1':reset_check=len(reset_events)==banks['counts'].get('resets',0);assert reset_check
    data=dict(status='PASS',provenance_checks='existing Stage 1 checks retained; only cache actor prefixes adapted',post_marker_direction_windows=[dict(domain=w['domain'],turn=w['turn'],window=w['window'],useful_units=w['useful_units'],empty_calibration=w['empty_calibration'],retired_user_instructions=w['metrics']['user_instructions'],counts=dict(window_counts[(w['domain'],w['turn'],w['window'])])) for w in windows],branch_counts=dict(counts),latencies={k:dict(count=len(v),mean=statistics.mean(v),max=max(v)) for k,v in latencies.items()},post_squash_effects=dict(effects),post_squash_examples=examples,p1_observed_prediction_domain_resets=reset_events if banks['mode']=='P1' else None,p1_reset_count_matches_native=reset_check,
              reset_scope_counts=dict(before_main=sum(e['tick']<boundaries[1]['tick'] for e in reset_events),main=sum(boundaries[1]['tick']<=e['tick']<=boundaries[2]['tick'] for e in reset_events),after_main=sum(e['tick']>boundaries[2]['tick'] for e in reset_events)) if banks['mode']=='P1' else None,
              scope='Prediction-origin main ROI for branch joins; cache effects classified system-wide by event ROI. Wrong-associated is not all speculative. Strict after-squash subset excludes merged/unknown origins. No causal cycle penalty is assigned.',host_seconds=time.monotonic()-start)
    (out/(args.label+'_joins.json')).write_text(json.dumps(data,indent=2));print(json.dumps(dict(status='PASS',events=result.get('events'),cache_coverage=result.get('l1i_coverage_fraction'),post_squash_effects=dict(effects),reset_check=reset_check,host_seconds=data['host_seconds'])))

if __name__=='__main__':main()
