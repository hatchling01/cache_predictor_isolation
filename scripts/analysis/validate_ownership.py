"""Stream observer lifecycle evidence and compare against independent FS evidence."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).parent))
from parse_stats import read_stats

def main():
    start=time.monotonic()
    p=argparse.ArgumentParser();p.add_argument('label');a=p.parse_args()
    folder=ROOT/'results/raw/stage2b/ownership'/a.label
    out=ROOT/'results/processed/stage2b/ownership';out.mkdir(parents=True,exist_ok=True)
    spec=importlib.util.spec_from_file_location('s2a',ROOT/'scripts/analysis/stage2a.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.OUT=out
    run=module.inspect(folder) # reuses arithmetic/ftrace/config checks, no simulations
    if run['exit_code']!=0:raise RuntimeError(run)
    path=folder/'ownership.tsv'
    stream=gzip.open(path.with_suffix('.tsv.gz'),'rt') if not path.exists() else path.open()
    active={};bindings={};counts=Counter();errors=[];registrations=[];changes=Counter();examples=[]
    pending_peak=0;roi_counts=Counter()
    work=[e for e in json.loads((folder/'host_events.json').read_text()) if e.get('cause') in ['workbegin','workend']]
    rois=[(work[i]['tick'],work[i+1]['tick'],work[i]['code']-99) for i in range(0,len(work),2)]
    def error(message):
        counts['errors']+=1
        if len(errors)<20:errors.append(message)
    with stream:
        for row in csv.DictReader(stream,delimiter='\t'):
            kind=row.pop('event');r={k:int(v) for k,v in row.items()}
            key=(r['tid'],r['seq']);owner=(r['domain'],r['user'],r['cr3'])
            now=(r['current_domain'],r['current_user'],r['current_cr3'])
            counts[kind]+=1
            if kind=='register':
                registrations.append(r)
                if r['domain'] not in [1,2] or not r['user']:error(['invalid registration',r])
                if r['cr3'] in bindings and bindings[r['cr3']]!=r['domain']:error(['conflict',r])
                bindings[r['cr3']]=r['domain'];continue
            if kind=='transition':
                counts['pending_sum_at_transitions']+=len(active)
                continue
            if kind=='predict':
                counts['predict_domain_'+str(r['domain'])]+=1
                if key in active:error(['duplicate',r])
                active[key]=(owner,r['pc'])
                pending_peak=max(pending_peak,len(active))
                if r['domain'] in [1,2] and (not r['user'] or bindings.get(r['cr3'])!=r['domain']):error(['unregistered user',r])
                if r['domain']==3 and r['user']:error(['kernel/user mismatch',r])
                for begin,end,d in rois:
                    if begin<r['tick']<end and r['user']:
                        roi_counts[str(d)+'/'+str(r['domain'])]+=1
                        if r['domain']!=d:error(['wrong ROI owner',r])
                continue
            counts[kind+'_domain_'+str(r['domain'])]+=1
            if key not in active:error(['missing prediction',kind,r]);continue
            if active[key]!=(owner,r['pc']):error(['original changed',kind,r])
            if owner!=now:
                changes[kind]+=1
                counts['context_change/'+kind+'/'+str(owner[0])+'->'+str(now[0])]+=1
                if len(examples)<12:examples.append(dict(event=kind,**r))
            if kind in ['commit','squash']:del active[key]
    expected=[(100+d,i) for i in range(6) for d in range(2)]
    actual=[(r['pc'],r['seq']) for r in registrations]
    if actual!=expected:error(['registration order',actual])
    if [r['tick'] for r in registrations]!=[e['tick'] for e in work if e['cause']=='workbegin']:error('registration/marker tick mismatch')
    if len(bindings)!=2:error(['binding count',bindings])
    for d in [1,2,3]:
        if not counts['predict_domain_'+str(d)]:error(['no predictions for domain',d])
    for event in ['spec_update','resolve','recover','commit','squash','transition']:
        if not counts[event]:error(['missing lifecycle/transition evidence',event])
    if not changes:error('no outstanding prediction observed across context change')
    native=json.loads((folder/'ownership.counts.json').read_text())
    missing={k:v for k,v in native.items() if k.startswith('missing/') or k=='registration_conflict'}
    if missing:error(['observer missing/conflict',missing])
    if native['pending_at_shutdown']!=len(active):error('shutdown pending mismatch')
    ref=ROOT/'results/raw/stage2a/restore_targeted'
    ticks={e['tick'] for e in work}
    aa={s['finalTick']:s for s in read_stats(ref/'stats.txt') if s['finalTick'] in ticks}
    bb={s['finalTick']:s for s in read_stats(folder/'stats.txt') if s['finalTick'] in ticks}
    differences=[];compared=0
    if aa.keys()!=bb.keys():error('reference/candidate marker ticks differ')
    for tick in sorted(ticks):
        if tick not in aa or tick not in bb:continue
        for k in aa[tick].keys()|bb[tick].keys():
            if k.startswith(('host','simFreq')):continue
            compared+=1
            if aa[tick].get(k)!=bb[tick].get(k):
                counts['nonhost_differences']+=1
                if len(differences)<10:differences.append([tick,k,aa[tick].get(k),bb[tick].get(k)])
    if counts['nonhost_differences']:error('reference counter differences')
    total=counts['predict']
    data=dict(status='PASS' if not errors else 'FAIL',mechanism='guest-assisted online workbegin/CR3 registration',
              scope='pinned nopti/nokaslr single-core fork workload; no task/mm reuse or general OS support',
              run=run,counts=dict(counts),roi_user_prediction_owners=dict(roi_counts),
              registered_address_spaces={str(k):v for k,v in bindings.items()},
              registrations=registrations,independently_validated_scheduler_markers=run['scheduler_markers'],
              lifecycle_original_differs_current=dict(changes),examples=examples,
              pending_peak=pending_peak,pending_at_exit=len(active),
              protected_user_prediction_fraction=(counts['predict_domain_1']+counts['predict_domain_2'])/total,
              known_prediction_fraction=1-counts['predict_domain_0']/total,
              mismatches=counts['errors'],errors=errors,
              nonhost_counters_compared=compared,nonhost_counter_differences=counts['nonhost_differences'],
              reference_differences=differences,host_analysis_seconds=time.monotonic()-start,
              unresolved_claims=['unknown/ambiguous predictions remain unknown','PID is corroborated by ftrace, not read by the observer',
                                 'guest registration is required; arbitrary scheduling/task reuse unsupported',
                                 'pending branches at simulation exit are censored, not falsely marked committed'])
    (out/(a.label+'_validation.json')).write_text(json.dumps(data,indent=2))
    print(json.dumps({k:data[k] for k in ['status','counts','lifecycle_original_differs_current','known_prediction_fraction','mismatches','errors','nonhost_counters_compared','nonhost_counter_differences','host_analysis_seconds']},indent=2))
    if data['status']!='PASS':raise SystemExit(1)

if __name__=='__main__':main()
