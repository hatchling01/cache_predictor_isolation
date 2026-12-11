"""Independent per-run guest/scheduler evidence, routing and P0 equivalence."""
import hashlib
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).parent))
from parse_stats import read_stats
MODES=['P0','P0M','P1','P2','P3']

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=MODES);args=parser.parse_args()
    start=time.monotonic();out=ROOT/'results/processed/stage2b/isolation';out.mkdir(exist_ok=True,parents=True)
    spec=importlib.util.spec_from_file_location('s2a',ROOT/'scripts/analysis/stage2a.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.OUT=out
    result=[]
    for mode in ([args.mode] if args.mode else MODES):
        folder=ROOT/'results/raw/stage2b/isolation'/mode;errors=[]
        run=m.inspect(folder) # arithmetic, actual current PID in ftrace, ROI and LRU
        if run['exit_code']!=0:raise RuntimeError(run)
        obs=json.loads((folder/'ownership.counts.json').read_text());core=json.loads((folder/'banks.json').read_text());assert core['mode']==mode
        if any(v for k,v in obs.items() if k.startswith('missing/') or k=='registration_conflict'):errors.append('observer missing/conflicting records')
        registrations=obs['registrations'];events=json.loads((folder/'host_events.json').read_text());begins=[e for e in events if e.get('cause')=='workbegin']
        if [(r['domain'],r['round'],r['tick']) for r in registrations]!=[(e['code']-99,i//2,e['tick']) for i,e in enumerate(begins)]:errors.append('online registration order/ticks')
        bindings={}
        for r in registrations:
            if r['user']!=1:errors.append('non-user registration')
            if r['domain'] in bindings and bindings[r['domain']]!=r['cr3']:errors.append('changed address binding')
            bindings[r['domain']]=r['cr3']
        if len(bindings)!=2 or len(set(bindings.values()))!=2:errors.append('two distinct registered spaces absent')
        counts=core['counts'];byphase={};violations=0
        def expected(d):return 0 if mode=='P0' else ((1 if d==3 else (2 if d==0 else 0)) if mode in ['P0M','P1'] else {1:0,2:1,3:2,0:3}[d])
        for key,n in counts.items():
            if '/d' not in key:continue
            phase,ds,bs=key.split('/');d=int(ds[1:]);b=int(bs[1:])
            if b!=expected(d):violations+=n
            byphase[phase]=byphase.get(phase,0)+n
        if violations:errors.append('bank routing')
        for phase,obsphase in [('predict','predict'),('speculate','spec_update'),('recover','recover'),('commit','commit'),('squash','squash')]:
            for d in range(4):
                if counts.get(f'{phase}/d{d}/b{expected(d)}',0)!=obs.get(f'{obsphase}/{d}',0):errors.append('phase ownership mismatch '+phase+'/'+str(d))
        if mode!='P0' and (counts['allocated']-counts['released']!=core['live'] or core['live']!=obs['pending_at_shutdown']):errors.append('history lifetime mismatch')
        shape=[(b['local'],b['history'],b['global'],b['choice']) for b in core['banks']]
        full=(2048,2048,8192,8192);half=(1024,1024,4096,4096)
        want=[full] if mode=='P0' else ([full]*3 if mode in ['P0M','P1'] else ([half,half,full,full] if mode=='P2' else [full]*4))
        if shape!=want:errors.append('bank geometry')
        if mode=='P1':
            if counts.get('initial_activation')!=1 or not counts.get('resets') or counts.get('reset_bits')!=counts['resets']*59405 or core['banks'][0]['generation']!=counts['resets']:errors.append('reset accounting')
        elif counts.get('resets',0):errors.append('unexpected reset')
        if mode in ['P2','P3'] and not sum(n for k,n in counts.items() if k.startswith('retention/')):errors.append('private reentry evidence absent')
        s1=json.loads((folder/'events.counts.json').read_text());sc=s1['counts']
        for phase,kind in [('predict','branch_predict'),('recover','branch_recovery'),('commit','branch_commit'),('squash','branch_discard')]:
            if byphase[phase]!=sc.get('cpu/'+kind,0):errors.append('Stage1 accounting '+kind)
        compared=0;differences=0
        if mode=='P0':
            ref=ROOT/'results/raw/stage2b/ownership/registration_v1';ticks={e['tick'] for e in run['roi_intervals']}
            aa={s['finalTick']:s for s in read_stats(ref/'stats.txt') if s['finalTick'] in ticks};bb={s['finalTick']:s for s in read_stats(folder/'stats.txt') if s['finalTick'] in ticks}
            if len(aa)!=24 or aa.keys()!=bb.keys():errors.append('P0 marker tick equivalence')
            for tick in aa.keys()&bb.keys():
                for k in aa[tick].keys()|bb[tick].keys():
                    if k.startswith(('host','simFreq')):continue
                    compared+=1;differences+=aa[tick].get(k)!=bb[tick].get(k)
            if differences:errors.append('P0 non-host counter equivalence')
            if s1!=json.loads((ref/'events.counts.json').read_text()):errors.append('P0 complete Stage1 equivalence')
        for name,row in json.loads((folder/'manifest.json').read_text())['files'].items():
            with (folder/name).open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=row['sha256']:errors.append('file hash '+name)
        result.append(dict(mode=mode,status='PASS' if not errors else 'FAIL',errors=errors,run=run,online_bindings=bindings,ownership_predictions={str(d):obs.get(f'predict/{d}',0) for d in range(4)},pc_privilege_ambiguous=obs.get('pc_privilege_ambiguous',0),independently_corroborated_registrations=len(registrations),bank_routing_violations=violations,core=core,phase_totals=byphase,reference_counters_compared=compared,reference_counter_differences=differences,stage1_accounting_compatible=not any('Stage1' in e for e in errors)))
        print(json.dumps(dict(mode=mode,status=result[-1]['status'],errors=errors,cycles=run['body_cycles'],user_instructions=run['body_user_instructions_total'],routing_violations=violations,resets=counts.get('resets',0),stale={k:v for k,v in counts.items() if k.startswith('stale/')},reference_differences=differences)),flush=True)
    data=dict(status='PASS' if all(x['status']=='PASS' for x in result) else 'FAIL',runs=result,host_analysis_seconds=time.monotonic()-start)
    (out/((args.mode+'_validation.json') if args.mode else 'validation.json')).write_text(json.dumps(data,indent=2));raise SystemExit(0 if data['status']=='PASS' else 1)

if __name__=='__main__':main()
