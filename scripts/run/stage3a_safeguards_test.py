#!/usr/bin/env python3
"""One-shot dummy-only checks; never invokes a scientific action or real budget."""
import ast,importlib.util,json,os,signal,subprocess,sys,tempfile,time
from pathlib import Path
sys.dont_write_bytecode=True
SCRIPT=Path(__file__).with_name('stage3a_pilot.py')
ast.parse(SCRIPT.read_text());ast.parse(Path(__file__).read_text())
spec=importlib.util.spec_from_file_location('pilot_safety',SCRIPT);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
if '--kvm-only' in sys.argv:
    from unittest.mock import patch
    from types import SimpleNamespace
    import stat
    started=time.monotonic();checks=[]
    def failure(stat_mode=stat.S_IFCHR,open_error=None,ioctl_error=None,version=12):
        with patch.object(m.Path,'stat',return_value=SimpleNamespace(st_mode=stat_mode)), patch.object(m.os,'open',side_effect=open_error,return_value=71) as opened, patch.object(m.fcntl,'ioctl',side_effect=ioctl_error,return_value=version) as ioctl, patch.object(m.os,'close') as closed:
            try:m.kvm_preflight()
            except RuntimeError:pass
            else:raise AssertionError('Environmental failure accepted')
            if stat_mode!=stat.S_IFCHR:opened.assert_not_called()
            elif open_error:ioctl.assert_not_called();closed.assert_not_called()
            else:closed.assert_called_once_with(71)
    with patch.object(m.Path,'stat',side_effect=FileNotFoundError('/dev/kvm')),patch.object(m.os,'open') as opened:
        try:m.kvm_preflight()
        except RuntimeError:pass
        else:raise AssertionError('Missing device accepted')
        opened.assert_not_called()
    checks.append('missing device refusal')
    failure(stat_mode=stat.S_IFREG);checks.append('character device required')
    failure(open_error=PermissionError(13,'denied'));checks.append('read/write access refusal')
    failure(ioctl_error=OSError(25,'unsupported'));checks.append('ioctl error closes descriptor')
    failure(version=11);checks.append('API version mismatch refusal')
    with patch.object(m.Path,'stat',return_value=SimpleNamespace(st_mode=stat.S_IFCHR)),patch.object(m.os,'open',return_value=71) as opened,patch.object(m.fcntl,'ioctl',return_value=12) as ioctl,patch.object(m.os,'close') as closed:
        assert m.kvm_preflight()==12
        opened.assert_called_once_with('/dev/kvm',os.O_RDWR|os.O_CLOEXEC);ioctl.assert_called_once_with(71,0xAE00,0);closed.assert_called_once_with(71)
    checks.append('successful API-only preflight; no VM creation')
    with patch.object(m,'kvm_preflight',side_effect=RuntimeError('mock environment failure')),patch.object(m,'reserve_attempt') as reserve,patch.object(m.Path,'mkdir') as mkdir,patch.object(m,'sha') as hashing:
        try:m._run_one(m.LABELS[0],time.monotonic()+150,[])
        except RuntimeError:pass
        else:raise AssertionError('Failed preflight continued')
        reserve.assert_not_called();mkdir.assert_not_called();hashing.assert_not_called()
    checks.append('environment failure precedes budget/output creation')
    tree=ast.parse(SCRIPT.read_text());body=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_run_one');source=ast.get_source_segment(SCRIPT.read_text(),body)
    assert source.index('kvm_preflight()')<source.index('sha(EXE)')<source.index('baseline(label)')<source.index('reserve_attempt(')<source.index('out.mkdir(')
    checks.append('simulator/checkpoint integrity checks remain before reservation')
    assert (m.SIM_TIMEOUT,m.ANALYZER_TIMEOUT,m.PILOT_TIMEOUT,m.CLEANUP_GRACE)==(120.0,20.0,150.0,3.0)
    print(json.dumps(dict(status='PASS',checks=checks,seconds=time.monotonic()-started,scientific_budget_consumed=0,real_simulations=0,compilations=0)))
    raise SystemExit(0)

start=time.monotonic();checks=[]
def refused(fn):
    try:fn()
    except (RuntimeError,FileExistsError):return
    raise AssertionError('Expected refusal')
def dead(pid):
    p=Path('/proc')/str(pid)/'stat'
    if not p.exists():return True
    text=p.read_text();return text[text.rfind(')')+2:].split()[0] in ('Z','X')
with tempfile.TemporaryDirectory(prefix='stage3a-dummy-') as tmp:
    root=Path(tmp)
    # Child ignores TERM; timeout must kill the entire separately sessioned group.
    pidfile=root/'child.pid'
    code="import os,signal,subprocess,sys,time;signal.signal(signal.SIGTERM,signal.SIG_IGN);p=subprocess.Popen([sys.executable,'-c','import signal,time;signal.signal(signal.SIGTERM,signal.SIG_IGN);time.sleep(30)']);open(sys.argv[1],'w').write(str(p.pid));time.sleep(30)"
    t=time.monotonic()
    try:m.supervised([sys.executable,'-c',code,str(pidfile)],0.18,time.monotonic()+4,grace=0.12)
    except subprocess.TimeoutExpired:pass
    else:raise AssertionError('Timeout did not fire')
    assert time.monotonic()-t<1.5 and pidfile.exists() and dead(int(pidfile.read_text()))
    checks+=['subprocess timeout','descendant SIGKILL and verified termination']
    # Complete-pilot alarm interrupts a running child; cleanup must still execute.
    old=m.PILOT_TIMEOUT;m.PILOT_TIMEOUT=3.12
    try:
        with m.pilot_deadline() as deadline:
            time.sleep(0.3)
    except m.PilotInterrupted:pass
    else:raise AssertionError('Complete-pilot deadline did not fire')
    finally:m.PILOT_TIMEOUT=old
    checks.append('complete-pilot deadline')
    old=m.PILOT_TIMEOUT;m.PILOT_TIMEOUT=3.5
    try:
        with m.pilot_deadline() as deadline:
            signal.setitimer(signal.ITIMER_REAL,0.08)
            m.supervised([sys.executable,'-c','import time;time.sleep(30)'],120,deadline,grace=0.05)
    except m.PilotInterrupted:pass
    else:raise AssertionError('Interruption did not fire')
    finally:m.PILOT_TIMEOUT=old
    checks.append('interruption group cleanup')
    # Nonzero parent exit with a live descendant must also clean its group.
    failpid=root/'failure-child.pid'
    failure="import subprocess,sys; p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)']);open(sys.argv[1],'w').write(str(p.pid));sys.exit(7)"
    result=m.supervised([sys.executable,'-c',failure,str(failpid)],1,time.monotonic()+4,grace=0.05)
    assert result.returncode==7 and dead(int(failpid.read_text()))
    checks.append('failure descendant cleanup')
    lock=root/'lock'
    with m.exclusion(lock):
        contender="import importlib.util,sys;from pathlib import Path;sys.dont_write_bytecode=True;s=importlib.util.spec_from_file_location('p',sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);ctx=m.exclusion(Path(sys.argv[2]));ctx.__enter__()"
        t=time.monotonic();child=subprocess.run([sys.executable,'-B','-c',contender,str(SCRIPT),str(lock)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=1)
        assert child.returncode!=0 and b'holds execution lock' in child.stderr and time.monotonic()-t<1
    checks.append('atomic nonblocking concurrent rejection')
    directory=root/'journal';raw=root/'raw';raw.mkdir()
    # Simulated original failure and authorized exception: never real records.
    import hashlib
    original_out=raw/(m.LABELS[0]+'_SRRIP');original_out.mkdir()
    console=original_out/'console.log';console.write_text('src/cpu/kvm/vm.cc:82: fatal: KVM: Failed to open /dev/kvm\n')
    original=dict(number=1,label=m.LABELS[0],output=str(original_out),status='FAILED',termination_verified=True,processes=[])
    m.atomic_record(directory/'attempt-1.json',original,exclusive=True)
    original_bytes=(directory/'attempt-1.json').read_bytes()
    policy=dict(max_attempts=5,replacement_limit=1,replaces_attempt=1,case=m.LABELS[0],authorization=m.BUDGET_REASON,original_attempt_sha256=m.sha(directory/'attempt-1.json'),original_console_sha256=m.sha(console))
    m.atomic_record(directory/'budget_policy.json',policy,exclusive=True)
    replacement_out=raw/(m.LABELS[0]+'_SRRIP_replacement1')
    refused(lambda:m.authorize(m.LABELS[1],True,True,True))
    m.authorize(m.LABELS[0],True,True,True)
    with m.exclusion(directory):
        refused(lambda:m.reserve_attempt(directory,raw,m.LABELS[0],replacement_out))
        refused(lambda:m.reserve_attempt(directory,raw,m.LABELS[0],raw/'wrong_name',True))
        a=m.reserve_attempt(directory,raw,m.LABELS[0],replacement_out,True)
        assert a[1]['number']==2 and a[1]['replacement_of']==1 and a[1]['replaced_output']==str(original_out)
        refused(lambda:m.prior_attempts(directory,raw))
        m.update_attempt(a,status='FAILED',termination_verified=True,error='simulated interrupted replacement')
        refused(lambda:m.reserve_attempt(directory,raw,m.LABELS[0],replacement_out,True))
        for i,label in enumerate(m.LABELS[1:],3):
            a=m.reserve_attempt(directory,raw,label,raw/(label+'_SRRIP'))
            assert a[1]['number']==i
            refused(lambda:m.prior_attempts(directory,raw))
            m.update_attempt(a,status='FAILED',termination_verified=True,error='simulated failed attempt')
        assert len(m.prior_attempts(directory,raw))==5
        refused(lambda:m.reserve_attempt(directory,raw,m.LABELS[0],raw/'sixth_SRRIP'))
    with m.exclusion(directory):
        assert len(m.prior_attempts(directory,raw))==5
        refused(lambda:m.reserve_attempt(directory,raw,m.LABELS[0],raw/'again_SRRIP',True))
    assert (directory/'attempt-1.json').read_bytes()==original_bytes
    assert m.read_budget_policy(directory)['max_attempts']==5
    checks+=['persistent five-attempt budget including failures','unresolved termination refusal','explicit one-time replacement linked to preserved attempt 1']
    # Selector uses validated PASS journal entries, not failed-result filenames.
    selector=root/'selector';processed=root/'processed';(processed/'runs').mkdir(parents=True)
    m.atomic_record(selector/'attempt-1.json',original,exclusive=True)
    failed_result=processed/'runs'/(original_out.name+'.json');failed_result.write_text(json.dumps(dict(status='PASS',errors=[],case=dict(label=original_out.name))))
    assert m.successful_result(m.LABELS[0],selector,processed) is None
    good=dict(number=2,label=m.LABELS[0],output=str(replacement_out),status='PASS',termination_verified=True,replacement_of=1)
    m.atomic_record(selector/'attempt-2.json',good,exclusive=True)
    good_result=processed/'runs'/(replacement_out.name+'.json');good_result.write_text(json.dumps(dict(status='PASS',errors=[],case=dict(label=replacement_out.name))))
    selected=m.successful_result(m.LABELS[0],selector,processed)
    assert selected[0]==good_result
    source=SCRIPT.read_text();tree=ast.parse(source)
    summary_source=ast.get_source_segment(source,next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='summary'))
    run_source=ast.get_source_segment(source,next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_run_one'))
    assert 'selected=successful_result(label)' in summary_source and 'RAW/p.stem' in summary_source
    assert "successful_result(LABELS[0]) is not None,'First pilot must pass'" in run_source
    checks.append('successful replacement analysis/prerequisite selection excludes failed initialization')
    out=root/'existing';out.mkdir();sentinel=out/'evidence';sentinel.write_text('preserve')
    refused(lambda:m.reject_existing(out,root/'absent.json'));assert sentinel.read_text()=='preserve'
    resultfile=root/'existing.json';resultfile.write_text('{}');refused(lambda:m.reject_existing(root/'absent',resultfile))
    checks.append('existing directory/result protection')
    for args in [(m.LABELS[0],False,True),(m.LABELS[0],True,False),('all',True,True),([m.LABELS[0],m.LABELS[1]],True,True)]:refused(lambda args=args:m.authorize(*args))
    m.authorize(m.LABELS[0],True,True)
    checks.append('explicit authorization and exactly one permitted case')
    fake=root/'proc';entry=fake/'987654';entry.mkdir(parents=True);(entry/'comm').write_text('gem5.opt');(entry/'cmdline').write_bytes(b'gem5.opt\0')
    refused(lambda:m.reject_active(fake));(entry/'comm').write_text('python3');(entry/'cmdline').write_bytes(b'python3\0/path/experiment.py\0')
    refused(lambda:m.reject_active(fake));checks.append('existing simulator/runner refusal')
assert (m.SIM_TIMEOUT,m.ANALYZER_TIMEOUT,m.PILOT_TIMEOUT,m.CLEANUP_GRACE,m.MAX_ATTEMPTS)==(120.0,20.0,150.0,3.0,5)
print(json.dumps(dict(status='PASS',checks=checks,seconds=time.monotonic()-start,real_simulations=0,compilations=0,scientific_budget_consumed=0)))
