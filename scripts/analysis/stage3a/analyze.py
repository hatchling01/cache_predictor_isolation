"""Validate controlled runs and export available metrics without causal guesses."""
from pathlib import Path
import argparse,configparser,json,re,statistics,sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts/analysis'))
from parse_stats import read_stats

CPU='board.processor.switch.core.'
def diff(a,b):return {k:b.get(k,0)-a.get(k,0) for k in a.keys()|b.keys() if a.get(k) is not None and b.get(k) is not None}
def value(d,name):return d.get(CPU+name)
def metric(d):
    ins=value(d,'commitStats0.numInsts');user=value(d,'commitStats0.numUserInsts');cycles=value(d,'numCycles')
    errors=value(d,'branchPred.mispredicted::flat4')
    cache={}
    for c in ['l1icaches','l1dcaches','l2cache']:
        prefix='board.cache_hierarchy.'+c+'.';row={}
        for field in ['overallAccesses','overallMisses','demandAccesses','demandMisses']:
            keys=[k for k in d if k.startswith(prefix+field+'::') and not k.endswith('::total')]
            row[field]=sum(d[k] for k in keys) if keys else None
        row['replacements']=d.get(prefix+'replacements')
        row['miss_mpki']=1000*row['overallMisses']/ins if row['overallMisses'] is not None and ins else None
        cache[c]=row
    return dict(instructions=ins,user_instructions=user,kernel_instructions=ins-user if ins is not None and user is not None else None,cycles=cycles,ipc=ins/cycles if cycles else None,cpi=cycles/ins if ins else None,
                conditional_predictions=value(d,'branchPred.condPredicted'),conditional_control_mispredictions=errors,conditional_control_mpki=1000*errors/ins if errors is not None and ins else None,
                branch_recoveries=None,corrected_branch_histories=sum(x for k,x in d.items() if k.startswith(CPU+'branchPred.corrected::flat')),
                target_provider_errors={k:x for k,x in d.items() if '.branchPred.targetWrong::' in k},
                direction_only_errors=None,direction_only_unavailable_reason='native conditional-control errors include target/BTB effects; direction-only supplied only by selected detailed trace joins',
                frontend_counters={k:x for k,x in d.items() if any(w in k.lower() for w in ['stall','fetch','bac','idlecycles']) and 'cache_hierarchy' not in k},cache_systemwide=cache)

def analyze(label):
    folder=ROOT/'results/raw/stage3a'/label;manifest=json.loads((folder/'manifest.json').read_text());assert manifest['exit_code']==0
    case=manifest['case'];guest=(folder/'board.pc.com_1.device').read_text();errors=[]
    outputs={int(d):int(v) for d,v in re.findall(r'S2C_DONE domain=(\d).*?value=(\d+)',guest)}
    expected={int(k):v for k,v in manifest['expected_outputs'].items()}
    if outputs!=expected or 'S2C_SUCCESS' not in guest:errors.append('work/output validation')
    warm={int(d):int(v) for d,v in re.findall(r'S2C_WARM domain=(\d).*?value=(\d+)',guest)}
    if warm!={int(k):v for k,v in manifest['expected_warmup'].items()}:errors.append('warmup output validation')
    ids={int(d):(int(pid),int(cpu),int(fn,16)) for d,pid,cpu,fn in re.findall(r'S2C_ID domain=(\d) pid=(\d+) cpu=(\d+) function=(0x[0-9a-f]+)',guest)}
    if len(ids)!=2 or len({x[0] for x in ids.values()})!=2 or any(x[1]!=0 for x in ids.values()):errors.append('process IDs/affinity')
    if len({x[2] for x in ids.values()})!=1:errors.append('shared function PC')
    geometry=json.loads((ROOT/'results/processed/stage2c/workload_build.json').read_text())['geometries'][case['condition']]
    if any(x[2]!=geometry['address'] for x in ids.values()):errors.append('binary branch layout address')
    scheduler=(folder/'scheduler.txt').read_text();current=None;reg=[];turns=[];switches=[]
    header=re.search(r'entries-in-buffer/entries-written: (\d+)/(\d+)',scheduler)
    if header and header[1]!=header[2]:errors.append('scheduler buffer overflow')
    for line in scheduler.splitlines():
        switch=re.search(r'sched_switch:.*?prev_pid=(\d+).*?next_pid=(\d+)',line)
        if switch:current=int(switch[2]);switches.append(tuple(map(int,switch.groups())))
        mark=re.search(r'S2C_(REG|TURN) domain=(\d) pid=(\d+) turn=(\d+)',line)
        if mark:
            kind,d,pid,t=mark.groups();d,pid,t=int(d),int(pid),int(t)
            if current!=pid or ids[d][0]!=pid:errors.append('independent scheduled PID mismatch')
            (reg if kind=='REG' else turns).append((d,t))
    nturn=case['total_units']//case['interval_units']
    if reg!=[(0,0),(1,0)] or turns!=[(d,t) for t in range(nturn) for d in [0,1]]:errors.append('scheduler marker/order mismatch')
    rows=[json.loads(line) for line in (folder/'snapshots.jsonl').read_text().splitlines()]
    stack={};pairs=[];turn_index={0:0,1:0}
    for row in rows:
        code=row['code']
        if row['cause']=='workbegin':
            index=turn_index.get(code-200,0) if code in [200,201] else 0
            stack[code]=(row,index)
        elif row['cause']=='workend':
            if code not in stack:errors.append('unmatched ROI marker');continue
            begin,index=stack.pop(code);data=diff(begin['stats'],row['stats']);pairs.append(dict(code=code,index=index,begin_tick=begin['tick'],end_tick=row['tick'],metrics=metric(data),deltas=data))
            if code in [200,201]:turn_index[code-200]+=1
    rois=[p for p in pairs if p['code'] in [200,201]];warms=[p for p in pairs if p['code'] in [300,301]];registers=[p for p in pairs if p['code'] in [100,101]]
    if len(rois)!=2*nturn or len(warms)!=2 or len(registers)!=2:errors.append('phase marker count')
    if max(p['end_tick'] for p in registers)>min(p['begin_tick'] for p in warms):errors.append('warmup before both registered')
    first=min(p['begin_tick'] for p in rois);last=max(p['end_tick'] for p in rois);start=next(x for x in rows if x['tick']==first and x['cause']=='workbegin');end=next(x for x in rows if x['tick']==last and x['cause']=='workend')
    total=metric(diff(start['stats'],end['stats']));summed={}
    for p in rois:
        for k,x in p['deltas'].items():summed[k]=summed.get(k,0)+x
    roi=metric(summed);cfg=configparser.ConfigParser();cfg.read(folder/'config.ini');period=int(cfg['board.clk_domain']['clock'].split()[0])
    total['elapsed_cycles']=(last-first)/period;total['useful_roi_cycle_fraction']=roi['cycles']/total['elapsed_cycles'];total['non_roi_cycles']=total['elapsed_cycles']-roi['cycles'];total['non_roi_user_instructions']=total['user_instructions']-roi['user_instructions']
    ownership=json.loads((folder/'ownership.counts.json').read_text());banks=json.loads((folder/'banks.json').read_text());registrations=ownership['registrations'];mode=case['mode']
    if len(registrations)!=2 or [(x['domain'],x['round']) for x in registrations]!=[(1,0),(2,0)] or len({x['cr3'] for x in registrations})!=2:errors.append('online registrations')
    if any(v for k,v in ownership.items() if k.startswith('missing/') or k=='registration_conflict'):errors.append('ownership lifecycle/conflict')
    def bank(d):return 0 if mode=='P0' else ((1 if d==3 else (2 if d==0 else 0)) if mode in ['P0M','P1'] else {1:0,2:1,3:2,0:3}[d])
    terminal_balance=sum(ownership.get('predict/'+str(d),0)-ownership.get('commit/'+str(d),0)-ownership.get('squash/'+str(d),0) for d in range(4))
    if terminal_balance!=ownership.get('pending_at_shutdown'):errors.append('ownership terminal balance')
    if mode!='P0' and banks['counts'].get('allocated',0)-banks['counts'].get('released',0)!=banks['live']:errors.append('bank history allocation balance')
    if mode!='P0' and banks['live']!=ownership['pending_at_shutdown']:errors.append('outstanding bank/observer agreement')
    violations=0
    for key,n in banks['counts'].items():
        if '/d' in key:
            phase,d,b=key.split('/');violations+=n if int(b[1:])!=bank(int(d[1:])) else 0
    if violations:errors.append('bank routing')
    for phase,op in [('predict','predict'),('speculate','spec_update'),('recover','recover'),('commit','commit'),('squash','squash')]:
        for d in range(4):
            if banks['counts'].get(f'{phase}/d{d}/b{bank(d)}',0)!=ownership.get(f'{op}/{d}',0):errors.append('original-owner phase accounting')
    for name,size in [('l1icaches',32768),('l1dcaches',32768),('l2cache',524288)]:
        group=cfg['board.cache_hierarchy.'+name]
        expected_policy='RRIPRP' if name=='l1icaches' else 'LRURP'
        policy=cfg[group['replacement_policy']]
        if int(group['size'])!=size or int(group['assoc'])!=8 or policy['type'] not in (('RRIPRP','BRRIPRP') if name=='l1icaches' else ('LRURP',)):errors.append('cache configuration '+name)
        if name=='l1icaches' and (int(policy['num_bits'])!=2 or int(policy['btp'])!=100 or policy['hit_priority'].lower()!='false'):errors.append('RRIP parameter mismatch')
    final=read_stats(folder/'stats.txt')[-1];laststats=rows[-1]['stats'];crosschecks={}
    for name in ['l1icaches','l1dcaches','l2cache']:
        for field in ['overallAccesses','overallMisses']:
            prefix='board.cache_hierarchy.'+name+'.'+field;keys=[k for k in laststats if k.startswith(prefix+'::') and not k.endswith('::total')]
            if keys:
                observed=sum(laststats[k] for k in keys);crosschecks[prefix]=observed==final.get(prefix+'::total')
                if not crosschecks[prefix]:errors.append('cache snapshot/native dump disagreement')
    if manifest.get('payload_checkpoint') and len(crosschecks)!=6:errors.append('required cache formula snapshots missing')
    metrics=[p['metrics']['user_instructions'] for p in rois]
    recovery=[]
    for p in pairs:
        if 500<=p['code']<520:
            d=(p['code']-500)//10;parent=next((x for x in rois if x['code']==200+d and x['begin_tick']<=p['begin_tick']<=p['end_tick']<=x['end_tick']),None)
            window=(p['code']-500)%10
            units=case['interval_units']//4+int(window<case['interval_units']%4)
            offset=None
            if parent:
                outer=next(x['stats'] for x in rows if x['tick']==parent['begin_tick'] and x['cause']=='workbegin')
                inner=next(x['stats'] for x in rows if x['tick']==p['begin_tick'] and x['code']==p['code'] and x['cause']=='workbegin')
                offset=value(diff(outer,inner),'commitStats0.numUserInsts')
            recovery.append(dict(domain=d,turn=parent['index'] if parent else None,window=window,useful_units=units,empty_calibration=units==0,reset_aligned=False,user_instruction_offset_from_outer_marker=offset,**p))
    fence=next((x for x in rows if x['code']==900 and x['cause']=='workbegin'),None)
    end_to_end=metric(diff(rows[0]['stats'],fence['stats'])) if fence else None
    if end_to_end:end_to_end['elapsed_cycles']=(fence['tick']-rows[0]['tick'])/period
    phase_bounds=dict(initialization_start=rows[0]['tick'],registration_begin=min(p['begin_tick'] for p in registers),both_registered=max(p['end_tick'] for p in registers),warmup_begin=min(p['begin_tick'] for p in warms),warmup_end=max(p['end_tick'] for p in warms),main_begin=first,main_end=last,final_sync_fence=fence['tick'] if fence else None,simulation_end=rows[-1]['tick'],clock_period_ticks=period)
    host=(folder/'host_time.txt').read_text();peak=re.search(r'Maximum resident set size \(kbytes\): (\d+)',host)
    result=dict(label=label,status='PASS' if not errors else 'FAIL',errors=errors,case=case,outputs=outputs,completed_useful_units_per_process=case['total_units'],processes=ids,
                measured_turn_user_instructions=dict(min=min(metrics),median=statistics.median(metrics),max=max(metrics)),roi=roi,total_main=total,end_to_end=end_to_end,phase_bounds=phase_bounds,warmup=warms,per_turn=rois,post_transition_windows=recovery,
                registration_before_warmup=True,independent_scheduling=dict(registrations=reg,turn_markers=len(turns),switches=len(switches)),ownership=ownership,ownership_terminal_balance=terminal_balance,bank_routing_violations=violations,banks=banks,
                cache_snapshot_crosschecks=crosschecks,host_seconds=manifest['host_seconds'],peak_rss_kib=int(peak[1]) if peak else None,
                host_bytes=sum(p.stat().st_size for p in folder.iterdir() if p.is_file()),scope='ROI cache counters are system-wide, not process-specific; native conditional-control errors are not direction-only; all fields retain measured interval definitions')
    out=ROOT/'results/processed/stage3a/runs';out.mkdir(exist_ok=True,parents=True);(out/(label+'.json')).write_text(json.dumps(result,indent=2))
    print(json.dumps({k:result[k] for k in ['label','status','errors','measured_turn_user_instructions','host_seconds']},separators=(',',':')),flush=True)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('label');a=p.parse_args();raise SystemExit(0 if analyze(a.label)['status']=='PASS' else 1)
