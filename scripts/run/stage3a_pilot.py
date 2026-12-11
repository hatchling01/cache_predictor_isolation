#!/usr/bin/env python3
"""Bounded Stage 3A pilot. Run in project root, in Ubuntu WSL.
prepare: create separate config/analyzer, inspect checkpoint and observer source; no simulation.
run LABEL --reviewed --authorize-one-run: at most one new restore, using exact baseline manifest and payload.
summary: offline only. Never builds gem5, creates checkpoints, or overwrites runs.
"""
import argparse, configparser, ctypes, datetime, fcntl, hashlib, json, os, re, resource, signal, stat, subprocess, sys, time
from contextlib import contextmanager
from pathlib import Path

R=Path.cwd(); N=Path.home()/'cache_predictor_isolation'
S=N/'simulator/gem5-stage2b'; EXE=S/'build/X86/gem5.opt'
OLD=R/'results/raw/stage2c'; OP=R/'results/processed/stage2c/runs'
RAW=R/'results/raw/stage3a'; PRO=R/'results/processed/stage3a'; LOG=R/'logs/stage3a'
CFG=R/'configs/experiments/stage3a/full_system.py'; ANA=R/'scripts/analysis/stage3a/analyze.py'
LABELS=['C_i32_P0M_s11','C_i32_P2_s11','D_i8_P0M_s11','D_i8_P2_s11']
EXPECTED='69237a19bdca8e1cec598bbee9823043d229746f410372b1d860a48c7cef9292'

def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def load(p): return json.loads(Path(p).read_text())
def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,indent=2)+'\n')
def replace_once(s,a,b):
    require(s.count(a)==1,'Expected unique source anchor: '+a);return s.replace(a,b,1)
def install(p,s):
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists(): require(p.read_text()==s,'Refusing to overwrite changed '+str(p))
    else: p.write_text(s)
def readcfg(p):
    c=configparser.ConfigParser(); require(c.read(p),'Missing config: '+str(p)); return c

SAFETY=PRO/'execution_safety'
SIM_TIMEOUT=120.0
ANALYZER_TIMEOUT=20.0
PILOT_TIMEOUT=150.0
CLEANUP_GRACE=3.0
MAX_ATTEMPTS=5
BUDGET_REASON="Stage 3A.3 authorized one replacement for attempt 1 KVM initialization failure"

class PilotInterrupted(RuntimeError): pass
class UnresolvedTermination(RuntimeError): pass

def authorize(label,reviewed,authorized,replacement=False):
    require(reviewed and authorized,'Require --reviewed and --authorize-one-run')
    require(isinstance(label,str) and label in LABELS,'Exactly one authorized case required')
    require(not replacement or label==LABELS[0],'Replacement authorization is restricted to C_i32_P0M_s11')

def atomic_record(path,data,exclusive=False):
    # Lock protects updates; fsync + rename protects the persistent journal.
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if exclusive:
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as f:
            json.dump(data,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    else:
        tmp=path.with_name(path.name+'.pending')
        with tmp.open('x') as f:
            json.dump(data,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

@contextmanager
def exclusion(directory):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    with (directory/'execution.lock').open('a+') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('Another pilot invocation holds execution lock')
        try:yield
        finally:fcntl.flock(lock,fcntl.LOCK_UN)

def prior_attempts(directory,raw):
    directory=Path(directory);records=[]
    require(not list(directory.glob('*.pending')),'Unresolved atomic journal update; manual review required')
    for p in sorted(directory.glob('attempt-*.json')):
        d=load(p);require(p.name==f"attempt-{len(records)+1}.json",'Invalid attempt journal sequence')
        require(d.get('termination_verified') is True and d.get('status') in ('PASS','FAILED'),'Previous attempt has unresolved termination; manual review required')
        records.append(d)
    recorded={d['output'] for d in records}
    require(all(str(p) in recorded for p in Path(raw).glob('*_SRRIP*')),'Existing unjournaled experiment; manual review required')
    return records

def read_budget_policy(directory):
    directory=Path(directory);policy=load(directory/'budget_policy.json')
    require(policy.get('max_attempts')==MAX_ATTEMPTS==5 and policy.get('replacement_limit')==1 and policy.get('replaces_attempt')==1 and policy.get('case')==LABELS[0] and policy.get('authorization')==BUDGET_REASON,'Invalid authorized five-attempt policy')
    original=directory/'attempt-1.json'
    require(sha(original)==policy['original_attempt_sha256'],'Original attempt changed')
    record=load(original);console=Path(record['output'])/'console.log'
    require(sha(console)==policy['original_console_sha256'],'Original failed console changed')
    require(record['number']==1 and record['label']==LABELS[0] and record['status']=='FAILED' and record['termination_verified'] is True,'Replacement requires preserved, terminated failed attempt 1')
    require('KVM: Failed to open /dev/kvm' in console.read_text(),'Documented KVM failure not found')
    return policy

def reserve_attempt(directory,raw,label,out,replacement=False):
    records=prior_attempts(directory,raw);policy=read_budget_policy(directory)
    require(len(records)<policy['max_attempts'],'Persistent five-attempt budget exhausted')
    if replacement:
        require(label==LABELS[0] and len(records)==1,'Only the explicit attempt-2 replacement of attempt 1 is authorized')
        require(not any(d.get('replacement_of')==1 for d in records),'Replacement already consumed; retries prohibited')
        require(Path(out).name==label+'_SRRIP_replacement1','Replacement requires its distinct output directory')
    else:
        require(not any(d['label']==label for d in records),'Case already attempted; retries prohibited')
    require(label in LABELS,'Not authorized')
    data=dict(number=len(records)+1,label=label,output=str(out),status='RESERVED',explicit_single_case_authorization=True,termination_verified=False,processes=[],events=[dict(event='reserved',utc=datetime.datetime.now(datetime.timezone.utc).isoformat())])
    if replacement:data.update(replacement_of=1,replacement_reason=BUDGET_REASON,replaced_output=records[0]['output'])
    path=Path(directory)/f"attempt-{len(records)+1}.json"
    atomic_record(path,data,exclusive=True)
    return path,data

def successful_result(label,directory=None,processed=None):
    # Only fully validated PASS journal entries are experimental data.
    directory=SAFETY if directory is None else Path(directory)
    processed=PRO if processed is None else Path(processed)
    candidates=[]
    for path in sorted(directory.glob('attempt-*.json')):
        record=load(path)
        if record.get('label')!=label or record.get('status')!='PASS' or record.get('termination_verified') is not True:continue
        result=processed/'runs'/(Path(record['output']).name+'.json')
        require(result.is_file(),'Passed attempt has no analysis result')
        data=load(result)
        require(data['status']=='PASS' and not data.get('errors') and data['case']['label']==Path(record['output']).name,'Invalid passed analysis result')
        candidates.append((result,data))
    require(len(candidates)<=1,'Ambiguous successful results for '+label)
    return candidates[0] if candidates else None

def update_attempt(attempt,**fields):
    path,data=attempt;data.update(fields);atomic_record(path,data)

def reject_existing(out,result):
    require(not Path(out).exists() and not Path(result).exists(),'Refusing existing run directory/result')

def reject_active(procroot=Path('/proc')):
    for entry in procroot.iterdir():
        if not entry.name.isdigit() or int(entry.name)==os.getpid():continue
        try:
            comm=(entry/'comm').read_text().strip()
            args=(entry/'cmdline').read_bytes().split(b'\0')
        except FileNotFoundError:continue
        except PermissionError:raise RuntimeError('Cannot verify active process '+entry.name)
        names=[Path(x.decode(errors='replace')).name for x in args if x]
        runner=any(n in ('stage3a_pilot.py','experiment.py','run_stage2c.sh','run_stage3a.sh') or (n.startswith('run_stage') and n.endswith('.sh')) for n in names)
        require(not comm.startswith('gem5') and not runner,'Existing gem5/experiment runner active: '+entry.name)

def group_running(pgid):
    live=[]
    for p in Path('/proc').glob('[0-9]*/stat'):
        try:
            text=p.read_text();fields=text[text.rfind(')')+2:].split()
            if int(fields[2])==pgid and fields[0] not in ('Z','X'):live.append(int(p.parent.name))
        except FileNotFoundError:continue
    return live

def reap_group(proc):
    proc.poll()
    while True:
        try:
            pid,_=os.waitpid(-proc.pid,os.WNOHANG)
            if not pid:break
        except ChildProcessError:break

def stop_group(proc,deadline,grace=CLEANUP_GRACE):
    # Signals cannot interrupt cleanup. SIGKILL of this supervisor leaves an
    # unresolved durable journal, which blocks every subsequent invocation.
    signals={signal.SIGINT,signal.SIGTERM,signal.SIGALRM}
    old=signal.pthread_sigmask(signal.SIG_BLOCK,signals)
    try:
        def send(sig):
            try:os.killpg(proc.pid,sig)
            except ProcessLookupError:pass
        send(signal.SIGTERM)
        until=min(time.monotonic()+min(grace,3.0),deadline-0.2)
        while time.monotonic()<until:
            reap_group(proc)
            if not group_running(proc.pid):return True
            time.sleep(0.01)
        send(signal.SIGKILL)
        while time.monotonic()<deadline:
            reap_group(proc)
            if not group_running(proc.pid):return True
            time.sleep(0.01)
        reap_group(proc)
        require(not group_running(proc.pid),'UNRESOLVED subprocess group '+str(proc.pid))
        return True
    finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)

def supervised(command,timeout,deadline,attempt=None,role='dummy',grace=CLEANUP_GRACE,**kwargs):
    remaining=min(float(timeout),deadline-time.monotonic()-3.0)
    require(remaining>0,'Pilot deadline exhausted before launch')
    libc=ctypes.CDLL(None,use_errno=True)
    require(libc.prctl(36,1,0,0,0)==0,'Cannot enable Linux child subreaper')
    proc=None;verified=False
    try:
        # Defer pending termination signals until the new group is known.
        blocked=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGINT,signal.SIGTERM,signal.SIGALRM})
        try:
            proc=subprocess.Popen(command,start_new_session=True,preexec_fn=lambda:signal.pthread_sigmask(signal.SIG_SETMASK,blocked),**kwargs)
            if attempt:
                attempt[1]['processes'].append(dict(role=role,pid=proc.pid,pgid=proc.pid,termination_verified=False))
                update_attempt(attempt,status='RUNNING')
        finally:signal.pthread_sigmask(signal.SIG_SETMASK,blocked)
        code=proc.wait(timeout=remaining)
        return subprocess.CompletedProcess(command,code)
    finally:
        if proc is not None:
            verified=stop_group(proc,min(deadline,time.monotonic()+3.0),grace)
            if attempt:
                attempt[1]['processes'][-1].update(returncode=proc.returncode,termination_verified=verified)
                update_attempt(attempt)

@contextmanager
def pilot_deadline():
    start=time.monotonic();deadline=start+PILOT_TIMEOUT
    def interrupt(sig,frame):raise PilotInterrupted('Pilot interrupted/deadline signal '+str(sig))
    previous={sig:signal.getsignal(sig) for sig in (signal.SIGALRM,signal.SIGINT,signal.SIGTERM)}
    for sig in previous:signal.signal(sig,interrupt)
    signal.setitimer(signal.ITIMER_REAL,PILOT_TIMEOUT-3.0)
    try:yield deadline
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        for sig,handler in previous.items():signal.signal(sig,handler)

def variants():
    cfg=(R/'configs/experiments/stage2c/full_system.py').read_text()
    cfg=replace_once(cfg,'SimpleIndirectPredictor,LRURP,DDR4_2400_16x4','SimpleIndirectPredictor,LRURP,RRIPRP,DDR4_2400_16x4')
    cfg=replace_once(cfg,'        for c in self.l1icaches+self.l1dcaches+[self.l2cache]:c.replacement_policy=LRURP();c.prefetcher=NULL',
'''        for c in self.l1icaches+self.l1dcaches+[self.l2cache]:c.replacement_policy=LRURP();c.prefetcher=NULL
        for c in self.l1icaches:c.replacement_policy=RRIPRP(num_bits=2,hit_priority=False,btp=100)''')
    ana=(R/'scripts/analysis/stage2c/analyze.py').read_text()
    ana=replace_once(ana,"ROOT/'results/raw/stage2c'/label","ROOT/'results/raw/stage3a'/label")
    ana=replace_once(ana,"ROOT/'results/processed/stage2c/runs'","ROOT/'results/processed/stage3a/runs'")
    ana=replace_once(ana,"        if int(group['size'])!=size or cfg[group['replacement_policy']]['type']!='LRURP':errors.append('cache configuration')",'''        expected_policy='RRIPRP' if name=='l1icaches' else 'LRURP'
        policy=cfg[group['replacement_policy']]
        if int(group['size'])!=size or int(group['assoc'])!=8 or policy['type']!=expected_policy:errors.append('cache configuration '+name)
        if name=='l1icaches' and (int(policy['num_bits'])!=2 or int(policy['btp'])!=100 or policy['hit_priority'].lower()!='false'):errors.append('RRIP parameter mismatch')''')
    # gem5 RRIPRP inherits BRRIPRP's SimObject type, so inspect actual config type.
    ana=replace_once(ana,"policy['type']!=expected_policy","policy['type'] not in (('RRIPRP','BRRIPRP') if name=='l1icaches' else ('LRURP',))")
    compile(cfg,str(CFG),'exec');compile(ana,str(ANA),'exec')
    return cfg,ana

def baseline(label,verify_checkpoint=True):
    require(label in LABELS,'Not authorized')
    m=load(OLD/label/'manifest.json'); b=load(OP/(label+'.json'));c=m['case']
    require(m['exit_code']==0 and b['status']=='PASS' and not b['errors'],'Unvalidated baseline '+label)
    require(m['executable_sha256']==EXPECTED and m['source_commit']=='030b98be3d6f436035be178e8b9b3072aca64250','Baseline executable mismatch')
    require(c['condition'] in ('C','D') and c['mode'] in ('P0M','P2') and c['seed']==11 and not c.get('detailed'),'Unexpected case')
    require(sha(OLD/label/'configuration.py')==m['configuration_sha256'],'Baseline config hash mismatch')
    require(sha(OLD/label/'payload.sh')==m['payload_sha256'],'Baseline payload hash mismatch')
    proof=load(m['payload_checkpoint_proof']);point=Path(m['payload_checkpoint'])
    require(proof['exit_code']==0 and proof['checkpoint']==str(point) and bool(proof['checkpoint_files']),'Unverified checkpoint')
    require('never activated' in proof['predictor_state'],'Unexpected checkpoint predictor state')
    if verify_checkpoint:
        for name,info in proof['checkpoint_files'].items():
            f=point/name;require(f.is_file() and f.stat().st_size==info['bytes'] and sha(f)==info['sha256'],'Checkpoint mismatch '+str(f))
    return m,b

def source_evidence():
    src=S/'src'; files=[src/'mem/cache/replacement_policies/ReplacementPolicies.py',src/'mem/cache/replacement_policies/brrip_rp.cc',src/'mem/cache/base.cc',src/'mem/cache/cache.cc',src/'mem/cache/tags/base_set_assoc.cc',src/'mem/cache/tags/base.cc']
    print('\n=== Policy/serialization excerpts ===')
    pat=re.compile(r'class (RRIPRP|BRRIPRP)|\bbtp\b|hitPriority|hit_priority|RRPV|rrpv|serialize|unserialize|bad_checkpoint|dirty cache|LRUReplData|metadata_(touch|reset)')
    for f in files:
        if not f.is_file():continue
        lines=f.read_text().splitlines();idx={j for i,l in enumerate(lines) if pat.search(l) for j in range(max(0,i-2),min(len(lines),i+3))}
        print('\n',f.relative_to(src))
        for i in sorted(idx):print(f'{i+1}: {lines[i]}')
    print('\n=== Instrumentation metadata casts / guards (all cache sources and base observer headers) ===')
    for f in list((src/'mem/cache').rglob('*.cc'))+list((src/'mem/cache').rglob('*.hh'))+list((src/'base').glob('*observer*'))+list((src/'base').glob('*stage1*')):
        lines=f.read_text(errors='replace').splitlines(); hits=[i for i,l in enumerate(lines) if re.search(r'LRUReplData|metadata_touch|metadata_reset|lruSnapshot|lru_snapshot|replacement.*[Ss]napshot',l)]
        if not hits:continue
        print('\n',f.relative_to(src))
        for i in sorted({j for x in hits for j in range(max(0,x-5),min(len(lines),x+6))}):print(f'{i+1}: {lines[i]}')

def prepare():
    require(sha(EXE)==EXPECTED,'Unexpected executable')
    cfg,ana=variants();install(CFG,cfg);install(ANA,ana)
    for label in LABELS:
        m,b=baseline(label)
        print('PASS baseline/payload/checkpoint:',label, 'ROI cycles',b['roi']['cycles'])
        # Cache checkpoint section names are evidence, not proof of safe restore.
        p=Path(m['payload_checkpoint'])/'m5.cpt'
        if p.is_file():
            lines=p.read_text(errors='replace').splitlines()
            print(' checkpoint cache-related headers:',[l for l in lines if l.startswith('[') and ('cache_hierarchy' in l or 'replacement_policy' in l)][:40])
            print(' checkpoint bad_checkpoint:',[l for l in lines if 'bad_checkpoint' in l][:20])
    source_evidence()
    print('\nPREPARED:',CFG,ANA,'\nNo simulations launched. Review checkpoint/cache observer safety before --reviewed.')

def check_config(old,new):
    a=readcfg(old);b=readcfg(new)
    prefix='board.cache_hierarchy.'; names=[prefix+x for x in ('l1icaches','l1dcaches','l2cache')]
    rp=a[names[0]]['replacement_policy'];rp2=b[names[0]]['replacement_policy']
    require(rp==rp2,'Policy object path changed')
    for section in set(a.sections())|set(b.sections()):
        if not section.startswith((prefix,'board.processor.switch.core','board.clk_domain')) or section==rp:continue
        require(section in a and section in b,'Unexpected config section '+section)
        require(dict(a[section])==dict(b[section]),'Unexpected configuration difference '+section)
    p=b[rp];require(p['type'] in ('BRRIPRP','RRIPRP') and p.getint('num_bits')==2 and p.getint('btp')==100 and not p.getboolean('hit_priority'),'Wrong policy parameters')
    require(b[b[names[1]]['replacement_policy']]['type']=='LRURP' and b[b[names[2]]['replacement_policy']]['type']=='LRURP','L1D/L2 policy changed')

def run(label,reviewed,authorized=False,replacement=False):
    authorize(label,reviewed,authorized,replacement)
    with exclusion(SAFETY):
        with pilot_deadline() as deadline:
            prior_attempts(SAFETY,RAW);reject_active()
            holder=[]
            try:
                _run_one(label,deadline,holder,replacement)
                update_attempt(holder[0],status='PASS',termination_verified=True)
            except BaseException as error:
                if holder:
                    attempt=holder[0]
                    verified=all(p['termination_verified'] for p in attempt[1]['processes'])
                    update_attempt(attempt,status='FAILED' if verified else 'UNRESOLVED',termination_verified=verified,error=repr(error))
                raise

def kvm_preflight():
    device=Path('/dev/kvm')
    try:info=device.stat()
    except OSError as error:raise RuntimeError('KVM environmental preflight: missing/inaccessible /dev/kvm: '+str(error)) from error
    require(stat.S_ISCHR(info.st_mode),'KVM environmental preflight: /dev/kvm is not a character device')
    try:fd=os.open(str(device),os.O_RDWR|os.O_CLOEXEC)
    except OSError as error:raise RuntimeError('KVM environmental preflight: O_RDWR access denied/failed; uid='+str(os.geteuid())+' groups='+str(os.getgroups())+': '+str(error)) from error
    try:
        try:version=fcntl.ioctl(fd,0xAE00,0) # KVM_GET_API_VERSION; no VM creation.
        except OSError as error:raise RuntimeError('KVM environmental preflight: KVM_GET_API_VERSION failed: '+str(error)) from error
        require(version==12,'KVM environmental preflight: unsupported API version '+str(version))
    finally:os.close(fd)
    return version

def _run_one(label,deadline,holder,replacement=False):
    kvm_preflight()
    require(sha(EXE)==EXPECTED,'Unexpected executable'); cfg,ana=variants();require(CFG.read_text()==cfg and ANA.read_text()==ana,'Prepared files differ')
    m,b=baseline(label);newlabel=label+('_SRRIP_replacement1' if replacement else '_SRRIP');out=RAW/newlabel;result=PRO/'runs'/(newlabel+'.json')
    reject_existing(out,result)
    if label!=LABELS[0]:require(successful_result(LABELS[0]) is not None,'First pilot must pass')
    # Reserve before creating output or launching anything; all failures consume it.
    holder.append(reserve_attempt(SAFETY,RAW,label,out,replacement))
    out.mkdir(parents=True,exist_ok=False);LOG.mkdir(parents=True,exist_ok=True)
    snapshot=out/'configuration.py';snapshot.write_text(cfg)
    command=list(m['command']);require(Path(command[0])==EXE and '--payload-ready' in command and '--restore' in command,'Unexpected original command')
    require(command.count('--outdir='+str(OLD/label))==1 and command.count(str(OLD/label/'configuration.py'))==1,'Original command paths differ')
    command[command.index('--outdir='+str(OLD/label))]='--outdir='+str(out)
    command[command.index(str(OLD/label/'configuration.py'))]=str(snapshot)
    case=dict(m['case'],label=newlabel,replacement_policy='SRRIP_FP_2bit',role='stage3a_pilot')
    new={k:m[k] for k in ['executable_sha256','source_commit','guest_binary_sha256','payload_sha256','expected_outputs','expected_warmup','payload_checkpoint','payload_checkpoint_proof']}
    new.update(case=case,command=command,configuration_sha256=sha(snapshot),baseline_label=label,start_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    if replacement:new.update(replacement_of=1,replacement_reason=BUDGET_REASON)
    save(out/'manifest.json',new)
    env=os.environ.copy();env.pop('OWNERSHIP_PREFIX',None);env.update(OWNERSHIP_SUMMARY=str(out/'ownership'),ISOLATION_PREFIX=str(out/'banks'),STAGE1_MODE='aggregate',STAGE1_PREFIX=str(out/'events'))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    start=time.monotonic()
    with (out/'console.log').open('w') as f:
        proc=supervised(['/usr/bin/time','-v','-o',str(out/'host_time.txt'),*command],SIM_TIMEOUT,deadline,holder[0],role='simulator',cwd=R,env=env,stdout=f,stderr=subprocess.STDOUT)
    new.update(exit_code=proc.returncode,host_seconds=time.monotonic()-start,files={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in out.iterdir() if p.is_file() and p.name!='manifest.json'})
    save(out/'manifest.json',new)
    require(proc.returncode==0,'Simulation failed; retained console: '+str(out/'console.log'))
    require('STAGE2C_RUN_COMPLETE' in (out/'console.log').read_text(),'Missing completion marker')
    check_config(OLD/label/'config.ini',out/'config.ini')
    with (LOG/(newlabel+'_analysis.log')).open('w') as f: proc=supervised([sys.executable,str(ANA),newlabel],ANALYZER_TIMEOUT,deadline,holder[0],role='analyzer',cwd=R,stdout=f,stderr=subprocess.STDOUT)
    require(proc.returncode==0,'Analysis failed; retained '+str(LOG/(newlabel+'_analysis.log')))
    r=load(result);require(r['status']=='PASS' and r['outputs']==b['outputs'] and r['completed_useful_units_per_process']==b['completed_useful_units_per_process'] and r['roi']['user_instructions']==b['roi']['user_instructions'],'Unmatched useful work')
    require(all(r['cache_snapshot_crosschecks'].values()) and len(r['cache_snapshot_crosschecks'])==6,'Native cache crosscheck failure')
    print(json.dumps(dict(label=newlabel,status='PASS',host_seconds=new['host_seconds'],roi_cycles=r['roi']['cycles'],l1i_mpki=r['roi']['cache_systemwide']['l1icaches']['miss_mpki']),indent=2))

def summary():
    rows=[]; contrasts=[]
    for label in LABELS:
        selected=successful_result(label)
        if selected is None:continue
        p,b=selected
        _,a=baseline(label,False)
        require(b['status']=='PASS' and b['outputs']==a['outputs'] and b['roi']['user_instructions']==a['roi']['user_instructions'],'Unmatched result')
        check_config(OLD/label/'config.ini',RAW/p.stem/'config.ini')
        for scope,field in [('roi','cycles'),('total_main','elapsed_cycles'),('end_to_end','elapsed_cycles')]:
            for policy,r in [('LRU',a),('SRRIP_FP_2bit',b)]:
                x=r[scope];cache=x['cache_systemwide']['l1icaches'];rows.append(dict(condition=r['case']['condition'],mode=r['case']['mode'],policy=policy,scope=scope,cycles=x[field],retired=x['instructions'],user_instructions=x['user_instructions'],conditional_control_mpki=x['conditional_control_mpki'],l1i_misses=cache['overallMisses'],l1i_mpki=cache['miss_mpki'],l1i_replacements=cache['replacements']))
    for c in ('C','D'):
        for scope in ('roi','total_main','end_to_end'):
            g={(r['policy'],r['mode']):r for r in rows if r['condition']==c and r['scope']==scope}
            if len(g)!=4:continue
            a,b,d,e=[g[k]['cycles'] for k in [('LRU','P0M'),('LRU','P2'),('SRRIP_FP_2bit','P0M'),('SRRIP_FP_2bit','P2')]]
            contrasts.append(dict(condition=c,scope=scope,lru_isolation_cycles=b-a,srrip_isolation_cycles=e-d,interaction_cycles=(e-d)-(b-a),interaction_pct_of_lru_shared=100*((e-d)-(b-a))/a,lru_isolation_pct=100*(b-a)/a,srrip_isolation_pct=100*(e-d)/d,relative_overhead_difference_pp=100*((e-d)/d-(b-a)/a)))
    result=dict(completed_new_runs=len(rows)//6,authorized_scientific_cases=4,persistent_attempt_ceiling=MAX_ATTEMPTS,measurements=rows,interactions=contrasts,limitations='Measured policy interaction, not causal wrong-path pollution; system-wide cache counters; conditional-control errors include target effects.')
    save(PRO/'pilot_summary.json',result);print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='action',required=True);sub.add_parser('prepare');s=sub.add_parser('run');s.add_argument('label',choices=LABELS);s.add_argument('--reviewed',action='store_true');s.add_argument('--authorize-one-run',action='store_true');s.add_argument('--replace-attempt-1',action='store_true');sub.add_parser('summary');a=p.parse_args()
    require((R/'scripts/analysis/stage2c/analyze.py').is_file(),'Run from project root')
    if a.action=='prepare':prepare()
    elif a.action=='run':run(a.label,a.reviewed,a.authorize_one_run,a.replace_attempt_1)
    else:summary()
