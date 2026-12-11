"""Reconcile actual detailed events with aggregates and offline provenance."""
from collections import Counter,defaultdict
import gzip
import json
from pathlib import Path
import statistics
import sys
from model import CATEGORIES,classify,ShadowLRU

def events(path):
    with gzip.open(path,'rt') as f:
        for line in f: yield json.loads(line)

def analyze(folder):
    trace=folder/'events.jsonl.gz'
    aggregate=json.loads((folder/'events.counts.json').read_text())
    parents={}; issued={}; ancestry=defaultdict(set); final={}
    predictions={}; resolved={}; recovery={}; committed=set(); discarded=set()
    counts=Counter(); last_id=0; markers={}; issues=[]; duplicates=[]; completions={}; closed_at={}; cache_entry={}
    for e in events(trace):
        assert e['event_id']==last_id+1,('event ordering',e['event_id'],last_id)
        last_id=e['event_id']; kind=e['event']; counts[e['actor']+'/'+kind]+=1
        if kind in ('request_create','request_clone'):
            rid=e['rid']; assert rid not in parents,('duplicate request',rid)
            parent=e.get('parent',0)
            assert not parent or parent in parents,('unknown clone parent',rid,parent)
            parents[rid]=parent
        elif kind=='fetch_issue':
            assert e['rid'] in parents and e['rid'] not in issued
            issued[e['rid']]=e; issues.append(e)
        elif kind=='fetch_ancestor':
            ancestry[e['rid']].add(e['seq'])
        elif kind=='fetch_complete': completions[e['rid']]=e
        elif kind in ('cache_hit','cache_miss') and e['actor']=='system.cpu.icache':
            cache_entry.setdefault(e['rid'],e['event_id'])
        elif kind=='fetch_final':
            assert e['rid'] not in final
            assert e['fetched']==e['retired']+e['discarded']+e['pending']
            assert e['pending']<2**63
            final[e['rid']]=e
        elif kind=='branch_predict':
            assert e['seq'] not in predictions,('duplicate branch prediction',e['seq'])
            predictions[e['seq']]=e
        elif kind=='branch_resolve':
            if e['seq'] in resolved: duplicates.append(e['seq'])
            resolved[e['seq']]=e
        elif kind=='branch_recovery': recovery[e['seq']]=e
        elif kind=='branch_commit': committed.add(e['seq']); closed_at[e['seq']]=e['event_id']
        elif kind=='branch_discard': discarded.add(e['seq']); closed_at[e['seq']]=e['event_id']
        elif kind=='roi_marker': markers[e['phase']]=e
    assert dict(counts)==aggregate['counts'],'Detailed trace/aggregate mismatch'
    assert last_id==aggregate['events']
    assert not committed.intersection(discarded),'Branch both committed and discarded'
    assert set(final)==set(issued),'Missing logical fetch final records'
    assert not duplicates,('duplicate execution resolution',duplicates[:10])
    for key,field in [('mapped_fetched_associations','fetched'),('mapped_retired_associations','retired'),('mapped_discarded_associations','discarded')]:
        assert sum(f[field] for f in final.values())==aggregate['tracking'].get(key,0)
    bad=set(recovery)|{sn for sn,e in resolved.items() if e['bad']}
    request_categories={rid:classify(final[rid],ancestry[rid],resolved,committed,bad) for rid in issued}
    root_cache={}
    def root(rid):
        if rid in root_cache: return root_cache[rid]
        seen=[]; current=rid
        while current and current not in issued:
            seen.append(current); current=parents.get(current,0)
        for child in seen: root_cache[child]=current
        return current
    def category(owners):
        if len(owners)>1: return 'mixed'
        return request_categories.get(next(iter(owners),0),'unknown')
    def cache_name(actor): return actor[:-5] if actor.endswith('.tags') else actor
    tables={'whole':defaultdict(Counter),'roi':defaultdict(Counter)}
    timings=Counter(); metadata_values=Counter(); exemplars=[]
    groups={}; responses={}; fill_owners={}
    shadow=ShadowLRU()
    reused=Counter(); remissed=Counter(); wrong_fills={}; wrong_evictions={}; reused_lines=defaultdict(set)
    begin=markers.get(1,{}).get('event_id',0)
    end=markers.get(2,{}).get('event_id',0)
    def outstanding_fetches(boundary):
        return sum(1 for rid,i in issued.items() if boundary and rid in cache_entry and cache_entry[rid]<boundary and
                   completions.get(rid,{}).get('event_id',float('inf'))>boundary)
    def unresolved_branches(boundary):
        return sum(1 for sn,p in predictions.items() if boundary and p['event_id']<boundary and
                   resolved.get(sn,{}).get('event_id',float('inf'))>boundary and
                   recovery.get(sn,{}).get('event_id',float('inf'))>boundary and
                   closed_at.get(sn,float('inf'))>boundary)
    roi_crossing_effects=Counter(); warm_state={}
    for e in events(trace):
        kind=e['event']; cache=cache_name(e['actor']); line=e.get('line',0)
        rid=e.get('rid',0)
        if rid: assert rid in parents,('unknown request ID in event',e['event_id'],rid)
        owners={root(rid)} if rid else {0}
        key=(cache,line)
        if kind=='mshr_allocate':
            assert key not in groups,('overlapping MSHRs',key,e['event_id'])
            groups[key]=set(owners)
        elif kind=='mshr_merge':
            groups.setdefault(key,{root(e['leader'])}).update(owners)
        elif kind=='cache_response':
            responses[key]=groups.pop(key,set(owners))
        elif kind=='fill':
            owners=responses.get(key,owners)
            fill_owners[key]=(set(owners),rid)
        elif kind in ('metadata_reset','valid_eviction','invalid_allocation'):
            group=fill_owners.get(key)
            if group and (rid==group[1] or root(rid) in group[0]): owners=group[0]
        cat=category(owners)
        scopes=['whole']+(['roi'] if begin<e['event_id']<end else [])
        if kind=='roi_marker':
            warm_state[str(e['phase'])]=sum(1 for c,s,w in shadow.slots if c=='system.cpu.icache')
        if kind in ('cache_hit','cache_miss','fill','valid_eviction','invalid_allocation','metadata_touch','metadata_reset','invalidate','mshr_allocate','mshr_merge','lower_transaction'):
            if kind=='invalidate': cat='unknown'
            for scope in scopes: tables[scope][cache][(kind,cat)]+=1
            if kind in ('metadata_touch','metadata_reset'):
                change='unknown_policy' if not e['known_lru'] else ('value_changed' if e['before']!=e['after'] else 'unchanged')
                for scope in scopes: metadata_values[(scope,cache,kind,cat,change)]+=1
            if 'roi' in scopes and any(issued.get(o,{}).get('event_id',float('inf'))<begin for o in owners):
                roi_crossing_effects[(cache,kind)]+=1
            bad_ancestors={sn for owner in owners for sn in ancestry.get(owner,()) if sn in bad}
            if bad_ancestors:
                oldest=min(bad_ancestors)
                resolution=resolved.get(oldest)
                timing='unobserved_resolution' if not resolution else ('before' if e['event_id']<resolution['event_id'] else 'after')
                if cache=='system.cpu.icache':
                    for scope in scopes: timings[(scope,kind,timing,cat)]+=1
                if len(exemplars)<20 and cat=='wrong_associated': exemplars.append(dict(e,category=cat,resolution_timing=timing,ancestor_seq=oldest))
        if kind=='victim_candidate': shadow.victim(cache,e)
        elif kind=='invalidate' and e['valid']: shadow.invalidate(cache,line)
        elif kind in ('metadata_touch','metadata_reset'): shadow.metadata(cache,e,kind=='metadata_reset')
        if kind=='invalidate' and e['valid']:
            wrong_fills.pop((cache,line),None)
        if kind in ('valid_eviction','invalid_allocation'):
            if kind=='valid_eviction': wrong_fills.pop((cache,e['victim']),None)
            wrong_fills.pop((cache,line),None)
            wrong_evictions.pop((cache,line),None)
            if cat=='wrong_associated': wrong_fills[(cache,line)]=e['event_id']
        if kind=='cache_hit' and cat in ('no_ancestry','confirmed'):
            if (cache,line) in wrong_fills and any(final.get(o,{}).get('retired',0)>0 for o in owners):
                reused[cache]+=1
                reused_lines[cache].add(line)
        if kind=='valid_eviction' and cat=='wrong_associated': wrong_evictions[(cache,e['victim'])]=e['event_id']
        elif kind=='cache_miss' and (cache,line) in wrong_evictions:
            remissed[cache]+=1
            wrong_evictions.pop((cache,line))
    assert not shadow.errors,('Unfiltered shadow mismatch',shadow.errors[:5])
    records=[]
    for scope,cache_tables in tables.items():
        for cache,table in cache_tables.items():
            for kind in sorted({k for k,c in table}):
                total=sum(table[(kind,c)] for c in CATEGORIES)
                for cat in CATEGORIES:
                    records.append({'scope':scope,'cache':cache,'event':kind,'category':cat,
                                    'count':table[(kind,cat)],'denominator':total,
                                    'fraction':table[(kind,cat)]/total if total else None})
    latencies=[]; committed_latencies=[]; roi_latencies=[]; errors=Counter(); max_unresolved=0
    for sn,p in predictions.items():
        max_unresolved=max(max_unresolved,p['unresolved'])
        actual=resolved.get(sn)
        if actual:
            latency=actual['tick']-p['tick']; assert latency>=0
            latencies.append(latency)
            if begin<p['event_id']<actual['event_id']<end: roi_latencies.append(latency)
            if sn in committed: committed_latencies.append(latency)
            if sn in bad:
                if p['conditional'] and p['direction']!=actual['taken']: errors['conditional_direction']+=1
                elif p['taken']!=actual['taken']: errors['effective_direction_or_btb']+=1
                elif p['target']!=actual['target']: errors['target']+=1
                else: errors['micro_pc_or_other']+=1
    issues.sort(key=lambda e:e['event_id'])
    import bisect
    issue_ids=[e['event_id'] for e in issues]
    restart=[]
    for sn,r in recovery.items():
        i=bisect.bisect_right(issue_ids,r['event_id'])
        if i<len(issues): restart.append(issues[i]['tick']-r['tick'])
    access=tables['whole']['system.cpu.icache']
    total=sum(access[('cache_hit',c)]+access[('cache_miss',c)] for c in CATEGORIES)
    precise=sum(access[('cache_hit',c)]+access[('cache_miss',c)] for c in CATEGORIES[:3])
    result={'events':last_id,'aggregate_reconciled':True,'request_ids':len(parents),'fetch_requests':len(issued),
        'fetch_categories':dict(Counter(request_categories.values())),
        'l1i_accesses':total,'l1i_coverage_fraction':precise/total if total else None,
        'l1i_ambiguous_fraction':(total-precise)/total if total else None,
        'accounting_records':records,'shadow':{'victims_checked':shadow.checked_victims,'metadata_checked':shadow.checked_metadata,'mismatches':len(shadow.errors)},
        'branch_populations':{'predicted':len(predictions),'executed_resolved':len(resolved),'committed':len(committed),
            'discarded':len(discarded),'max_observed_unresolved':max_unresolved,'resolution_pair_coverage':len(latencies)/len(predictions) if predictions else None},
        'committed_bad_predictions_observed':len(committed & bad),
        'resolution_latency_ticks':{'count':len(latencies),'mean':statistics.mean(latencies) if latencies else None,
            'max':max(latencies,default=None),'committed_count':len(committed_latencies),'committed_mean':statistics.mean(committed_latencies) if committed_latencies else None},
        'resolution_latency_histogram_ticks':dict(sorted(Counter(latencies).items())),
        'resolution_latency_roi_ticks':{'count':len(roi_latencies),'mean':statistics.mean(roi_latencies) if roi_latencies else None},
        'resolution_latency_histogram_roi_ticks':dict(sorted(Counter(roi_latencies).items())),
        'feedback_to_next_fetch_request_ticks':{'count':len(restart),'mean':statistics.mean(restart) if restart else None},
        'executed_misprediction_types':dict(errors),
        'effects_by_resolution':[{'scope':s,'event':k,'timing':t,'category':c,'count':n} for (s,k,t,c),n in timings.items()],
        'metadata_value_activity':[{'scope':s,'cache':c,'event':k,'category':cat,'value_effect':v,'count':n} for (s,c,k,cat,v),n in metadata_values.items()],
        'wrong_fill_later_useful_hit_events':dict(reused),'wrong_fill_later_useful_unique_lines':{c:len(lines) for c,lines in reused_lines.items()},
        'wrong_victim_later_miss_events':dict(remissed),
        'outstanding_mshr_groups_at_end':len(groups),
        'roi_boundaries':{'outstanding_fetches_start':outstanding_fetches(begin),'outstanding_fetches_end':outstanding_fetches(end),
            'outstanding_fetch_definition':'Observed L1I entry before boundary without completion yet; not all virtual-request creations',
            'unentered_creations_without_completion':sum(rid not in cache_entry and rid not in completions for rid in issued),
            'unresolved_branches_start':unresolved_branches(begin),'unresolved_branches_end':unresolved_branches(end),
            'resident_l1i_lines_by_marker':warm_state,
            'effects_with_pre_roi_fetch_origin':[{'cache':c,'event':k,'count':v} for (c,k),v in roi_crossing_effects.items()]},
        'wrong_associated_examples':exemplars,
        'claims':'Observed associations and timestamp-LRU checks; no avoidable-miss or causal performance estimate'}
    return result

if __name__=='__main__':
    folder=Path(sys.argv[1]); result=analyze(folder)
    target=folder/'trace_analysis.json'
    target.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k in ('events','fetch_requests','l1i_coverage_fraction','branch_populations','shadow')},indent=2))
