"""Reconcile small FS experiments using existing statistics parser and guest evidence."""
from pathlib import Path
import configparser,hashlib,json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from parse_stats import read_stats
ROOT=Path(__file__).resolve().parents[2]
RAW=ROOT/'results/raw/stage2a';OUT=ROOT/'results/processed/stage2a'
OUT.mkdir(parents=True,exist_ok=True)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def expected():
    sums=[0,0];rows=[];mask=(1<<64)-1
    for r in range(6):
        for d in range(2):
            x=r+17
            for i in range(64):
                if d:x=(x*5+3)&mask if x&2 else (x>>1)+11
                else:x=(x*3+1)&mask if x&1 else (x>>1)+7
            sums[d]=(sums[d]+x)&mask;rows.append((d,r,sums[d]))
    return rows
def inspect(folder):
    m=json.loads((folder/'manifest.json').read_text());row={'name':folder.name,'exit_code':m.get('exit_code'),'host_wall_seconds':m.get('host_wall_seconds'),'mode':m['mode'],'restore':m['restore']}
    if (folder/'host_time.txt').exists():
        t=(folder/'host_time.txt').read_text();match=re.search(r'Maximum resident set size \(kbytes\): (\d+)',t)
        row['peak_rss_kib']=int(match[1]) if match else None
    if m.get('exit_code')!=0:return row
    guest=(folder/'board.pc.com_1.device').read_text()
    turns=[tuple(map(int,x)) for x in re.findall(r'^S2A_TURN domain=(\d) round=(\d+) sum=(\d+)',guest,re.M)]
    ids=[tuple(map(int,x)) for x in re.findall(r'^S2A_ID domain=(\d) pid=(\d+) ppid=(\d+) cpu=(\d+)',guest,re.M)]
    assert turns==expected(),folder
    assert len(ids)==2 and len({x[1] for x in ids})==2 and all(x[3]==0 for x in ids)
    assert 'STAGE2A_GUEST_STATUS=0' in guest and 'STAGE2A_GUEST_DONE' in guest
    scheduler=guest.split('STAGE2A_SCHED_TRACE_BEGIN\n',1)[1].split('STAGE2A_SCHED_TRACE_END',1)[0]
    (folder/'scheduler_extracted.txt').write_text(scheduler)
    pid_by_domain={d:pid for d,pid,ppid,cpu in ids};current=None;marks=[];switches=[]
    for line in scheduler.splitlines():
        s=re.search(r'sched_switch: prev_comm=(.*?) prev_pid=(\d+).*?next_comm=(.*?) next_pid=(\d+)',line)
        if s:
            before,after=int(s[2]),int(s[4]);current=after
            switches.append({'previous_pid':before,'next_pid':after,'text':line})
        marker=re.search(r'tracing_mark_write: S2A domain=(\d) pid=(\d+) round=(\d+)',line)
        if marker:
            d,pid,r=map(int,marker.groups());assert pid==pid_by_domain[d] and current==pid,(line,current)
            marks.append((d,r))
    assert marks==[(d,r) for r in range(6) for d in range(2)]
    events=json.loads((folder/'host_events.json').read_text());work=[e for e in events if e.get('cause') in ['workbegin','workend']]
    assert [(e['cause'],e['code']) for e in work]==[(c,100+d) for r in range(6) for d in range(2) for c in ['workbegin','workend']]
    blocks=read_stats(folder/'stats.txt');cpu='board.processor.switch.core'
    intervals=[]
    for i,e in enumerate(work):
        candidates=[s for s in blocks if s['finalTick']==e['tick']];assert len(candidates)==1,(folder,e,len(candidates))
        s=candidates[0];assert s[cpu+'.numCycles']>0
        intervals.append({'index':i,'end_kind':e['cause'],'domain':e['code']-100,'tick':e['tick'],'instructions':s[cpu+'.commitStats0.numInsts'],'user_instructions':s[cpu+'.commitStats0.numUserInsts'],'cycles':s[cpu+'.numCycles'],'l1i_misses':s.get('board.cache_hierarchy.l1icaches.overallMisses::total')})
    cfg=configparser.ConfigParser();cfg.read(folder/'config.ini')
    for name,size in [('l1icaches',32768),('l1dcaches',32768),('l2cache',524288)]:
        section=cfg['board.cache_hierarchy.'+name];assert int(section['size'])==size and int(section['assoc'])==8
        assert cfg[section['replacement_policy']]['type']=='LRURP'
    assert cfg['board']['cache_line_size']=='64'
    assert cfg[cpu]['commitWidth']=='4'
    assert cfg[cpu+'.branchPred.conditionalBranchPred']['type']=='TournamentBP'
    switch=next(e for e in events if e['kind']=='switched_o3');last=events[-1]
    measured_seconds=last['host_since_instantiate_start']-switch['host_since_instantiate_start']
    # Exclude pre-switch/boot dumps; final duplicate dump is counted only once.
    unique={s['finalTick']:s for s in blocks if s['finalTick']>switch['tick']}
    instructions=sum(s[cpu+'.commitStats0.numInsts'] for s in unique.values())
    body=[x for x in intervals if x['end_kind']=='workend']
    row.update(guest_ids=ids,validated_turns=len(turns),scheduler_switches=len(switches),direct_switches_between_domains=sum(s['previous_pid'] in pid_by_domain.values() and s['next_pid'] in pid_by_domain.values() and s['previous_pid']!=s['next_pid'] for s in switches),scheduler_markers=len(marks),roi_intervals=intervals,body_user_instructions=[x['user_instructions'] for x in body],body_instructions=sum(x['instructions'] for x in body),body_user_instructions_total=sum(x['user_instructions'] for x in body),body_cycles=sum(x['cycles'] for x in body),o3_host_seconds=measured_seconds,o3_total_instructions=instructions,o3_instructions_per_host_second=instructions/measured_seconds,restore_or_instantiate_seconds=events[0]['host_since_instantiate_start'],cache_and_predictor_configuration_verified=True)
    boot=next((e for e in events if e['kind']=='boot_exit'),None)
    checkpoint=next((e for e in events if e['kind']=='checkpoint_saved'),None)
    if boot:row['linux_boot_seconds']=boot['host_since_instantiate_start']-events[0]['host_since_instantiate_start']
    if checkpoint:row['checkpoint_creation_seconds']=checkpoint['host_since_instantiate_start']-boot['host_since_instantiate_start']
    (OUT/(folder.name+'.json')).write_text(json.dumps(row,indent=2))
    return row
def main():
    previous=json.loads((RAW/'setup/previous_stages.json').read_text())
    assert all(sha(ROOT/name)==digest for name,digest in previous['files'].items())
    assert all(sha(name)==digest for name,digest in previous['executables'].items())
    summaries=[inspect(p.parent) for p in sorted(RAW.glob('*/manifest.json'))]
    good=[r for r in summaries if r.get('validated_turns')==12]
    comparisons=[]
    if len(good)>1:
        reference=good[0]
        for r in good[1:]:
            marker_ticks={e['tick'] for e in reference['roi_intervals']}
            a={s['finalTick']:s for s in read_stats(RAW/reference['name']/'stats.txt') if s['finalTick'] in marker_ticks}
            b={s['finalTick']:s for s in read_stats(RAW/r['name']/'stats.txt') if s['finalTick'] in marker_ticks}
            differences=[];compared=0
            for tick in sorted(marker_ticks):
                if tick not in a or tick not in b:differences.append({'tick':tick,'missing_dump':True});continue
                keys={k for k in a[tick].keys()|b[tick].keys() if not k.startswith(('host','simFreq'))}
                compared+=len(keys)
                differences.extend({'tick':tick,'statistic':k,'reference':a[tick].get(k),'candidate':b[tick].get(k)} for k in sorted(keys) if a[tick].get(k)!=b[tick].get(k))
            comparisons.append({'reference':reference['name'],'candidate':r['name'],'body_user_instructions_equal':reference['body_user_instructions']==r['body_user_instructions'],'all_marker_interval_counters_equal':reference['roi_intervals']==r['roi_intervals'],'nonhost_counters_compared':compared,'nonhost_differences':differences,'all_nonhost_counters_equal':not differences})
    result={'previous_stage_file_hashes_verified':len(previous['files']),'previous_executable_hashes_verified':len(previous['executables']),'runs':summaries,'comparisons':comparisons,'expected_turn_outputs':expected()}
    (OUT/'validation.json').write_text(json.dumps(result,indent=2));print(json.dumps({'successful_runs':len(good),'attempts':len(summaries),'preserved_previous_files':len(previous['files']),'comparisons':comparisons}))
if __name__=='__main__':main()
