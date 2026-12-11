"""Strict-subset proof of old instruction fetch effects after actual fetch squash."""
from collections import Counter,defaultdict
import json
from common import ROOT
from analyze_trace import events
from model import classify

name='equivalence/branch'
folder=ROOT/'results/raw/stage1'/name/'enabled'
trace=folder/'events.jsonl.gz'
parents={}; issues={}; ancestry=defaultdict(set); final={}; resolved={}; committed=set(); bad=set()
squashes=defaultdict(list); merge_pairs=[]; completions={}
for e in events(trace):
    k=e['event']
    if k in ('request_create','request_clone'): parents[e['rid']]=e.get('parent',0)
    elif k=='fetch_issue': issues[e['rid']]=e
    elif k=='fetch_ancestor': ancestry[e['rid']].add(e['seq'])
    elif k=='fetch_final': final[e['rid']]=e
    elif k=='branch_resolve':
        resolved[e['seq']]=e
        if e['bad']: bad.add(e['seq'])
    elif k=='branch_recovery': bad.add(e['seq'])
    elif k=='branch_commit': committed.add(e['seq'])
    elif k=='fetch_squash': squashes[e['seq']].append(e)
    elif k=='mshr_merge' and e['actor']=='system.cpu.icache': merge_pairs.append((e['rid'],e['leader']))
    elif k=='fetch_complete': completions[e['rid']]=e
def origin(rid):
    while rid and rid not in issues: rid=parents.get(rid,0)
    return rid
merged={origin(rid) for pair in merge_pairs for rid in pair}
counts=Counter(); examples=[]
for e in events(trace):
    if e['actor']!='system.cpu.icache' or e['event'] not in ('fill','valid_eviction'): continue
    rid=origin(e['rid'])
    if not rid or rid in merged: continue
    if classify(final.get(rid),ancestry[rid],resolved,committed,bad)!='wrong_associated': continue
    counts['eligible_nonmerged_wrong_associated_'+e['event']]+=1
    boundaries=[s for sn in ancestry[rid]&bad for s in squashes[sn]
                if issues[rid]['event_id']<s['event_id']<e['event_id']]
    if boundaries:
        counts[e['event']+'_after_matching_fetch_squash']+=1
        if len(examples)<12:
            boundary=min(boundaries,key=lambda s:s['event_id'])
            examples.append({'event':e['event'],'request_id':rid,'ancestor_seq':boundary['seq'],
                'request_issue_tick':issues[rid]['tick'],'request_issue_event_id':issues[rid]['event_id'],
                'fetch_squash_tick':boundary['tick'],'fetch_squash_event_id':boundary['event_id'],
                'cache_effect_tick':e['tick'],'cache_effect_event_id':e['event_id'],
                'line':e['line'],'cpu_completion':completions.get(rid)})
out={'run':name,'population':'L1I nonmerged wrong-associated origins only; merged/unknown cases excluded',
     'counts':dict(counts),'examples':examples,'causal_performance_claim':False}
(ROOT/'results/processed/stage1/post_squash_effects.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'counts':dict(counts),'example_count':len(examples)},indent=2))
