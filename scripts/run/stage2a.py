"""Small full-system batch runner; no existing output directory is overwritten."""
from pathlib import Path
import argparse,base64,datetime,hashlib,json,os,resource,shutil,subprocess,time
ROOT=Path(__file__).resolve().parents[2]
NATIVE=Path.home()/'cache_predictor_isolation'
SRC=NATIVE/'simulator/gem5-stage1'
RAW=ROOT/'results/raw/stage2a'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def setup():
    logs=ROOT/'logs/stage2a';logs.mkdir(parents=True,exist_ok=True)
    target=RAW/'setup';target.mkdir(parents=True,exist_ok=True)
    preservation=target/'previous_stages.json'
    if not preservation.exists():
        names=subprocess.check_output(['git','-C',str(ROOT),'ls-tree','-r','--name-only','0ab039f'],text=True).splitlines()
        data={'project_commit':'0ab039f','files':{s:sha(ROOT/s) for s in names},'executables':{str(NATIVE/'simulator'/s/'build/X86/gem5.opt'):sha(NATIVE/'simulator'/s/'build/X86/gem5.opt') for s in ['gem5','gem5-stage1']}}
        preservation.write_text(json.dumps(data,indent=2))
    bindir=NATIVE/'benchmarks/stage2a';bindir.mkdir(parents=True,exist_ok=True)
    binary=bindir/'alternating'
    command=['gcc','-O2','-static','-fno-pie','-no-pie','-fno-if-conversion','-I'+str(SRC/'include'),str(ROOT/'benchmarks/source/stage2a/alternating.c'),str(SRC/'util/m5/src/abi/x86/m5op.S'),'-o',str(binary)]
    with (logs/'guest_build.log').open('w') as f:subprocess.run(command,check=True,stdout=f,stderr=subprocess.STDOUT)
    native=subprocess.run([str(binary),'native'],text=True,capture_output=True,check=True)
    (logs/'native.stdout').write_text(native.stdout);(logs/'native.stderr').write_text(native.stderr)
    symbols=subprocess.check_output(['nm','-n','-S',str(binary)],text=True);(logs/'guest_symbols.txt').write_text(symbols)
    encoded=base64.b64encode(binary.read_bytes()).decode()
    guest='''#!/bin/bash
set -eux
echo STAGE2A_LINUX_READY
uname -a
cat /proc/cmdline
mount -t debugfs debugfs /sys/kernel/debug || true
T=/sys/kernel/debug/tracing
if [ -d "$T/events/sched/sched_switch" ]; then
 echo 0 > "$T/tracing_on"
 echo > "$T/trace"
 echo 4096 > "$T/buffer_size_kb"
 echo 1 > "$T/events/sched/sched_switch/enable"
 echo 1 > "$T/tracing_on"
 echo STAGE2A_SCHED_TRACE_AVAILABLE
else
 echo STAGE2A_SCHED_TRACE_UNAVAILABLE
fi
base64 -d > /tmp/stage2a <<'STAGE2A_BINARY'
'''+encoded+'''
STAGE2A_BINARY
chmod +x /tmp/stage2a
echo STAGE2A_CHECKPOINT_READY
m5 exit
echo STAGE2A_O3_BEGIN
/tmp/stage2a gem5
status=$?
echo STAGE2A_GUEST_STATUS=$status
if [ -d "$T/events/sched/sched_switch" ]; then
 echo 0 > "$T/tracing_on"
 echo STAGE2A_SCHED_TRACE_BEGIN
 cat "$T/trace"
 echo STAGE2A_SCHED_TRACE_END
fi
echo STAGE2A_GUEST_DONE
m5 exit
'''
    # Do not echo the embedded static binary into the guest console.
    guest=guest.replace('set -eux','set -eu')
    script=bindir/'guest.sh';script.write_text(guest)
    (target/'guest_build.json').write_text(json.dumps({'command':command,'binary':str(binary),'binary_sha256':sha(binary),'guest_script':str(script),'guest_script_sha256':sha(script)},indent=2))
    print('Guest compiled and native outputs recorded',flush=True)
def run(a):
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    Path('/proc/self/coredump_filter').write_text('0')
    out=RAW/a.label
    if out.exists():raise RuntimeError('Refusing overwrite: '+str(out))
    out.mkdir(parents=True)
    build=json.loads((RAW/'setup/guest_build.json').read_text());resources=json.loads((RAW/'setup/resources.json').read_text());resources={r['id']:r for r in resources}
    exe=SRC/'build/X86/gem5.opt';cfg=ROOT/'configs/experiments/stage2a/full_system.py'
    shutil.copyfile(cfg,out/'full_system.py')
    checkpoint=NATIVE/'checkpoints/stage2a/post_boot'
    if not a.restore and checkpoint.exists():raise RuntimeError('Refusing to overwrite existing post-boot checkpoint: '+str(checkpoint))
    if a.restore and not checkpoint.is_dir():raise RuntimeError('Requested checkpoint does not exist: '+str(checkpoint))
    checkpoint.parent.mkdir(parents=True,exist_ok=True)
    command=[str(exe),'--outdir='+str(out),'--listener-mode=off']
    if a.trace:command+=['--debug-file=exec.trace']
    command += [str(cfg),'--kernel',resources['x86-linux-kernel-5.4.49']['path'],'--disk',resources['x86-ubuntu-18.04-img']['path'],'--guest-script',build['guest_script'],'--checkpoint',str(checkpoint),'--boot-cpu',a.boot_cpu]
    if a.restore:command+=['--restore']
    if a.trace:command+=['--targeted-debug']
    env=os.environ.copy();env.update(STAGE1_MODE=a.mode,STAGE1_PREFIX=str(out/'events'))
    record={'command':command,'mode':a.mode,'restore':a.restore,'seed':5489,'source_commit':subprocess.check_output(['git','-C',str(SRC),'rev-parse','HEAD'],text=True).strip(),'executable_sha256':sha(exe),'config_sha256':sha(cfg),'binary_sha256':build['binary_sha256'],'guest_script_sha256':build['guest_script_sha256'],'resources':resources,'start_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    (out/'manifest.json').write_text(json.dumps(record,indent=2))
    start=time.monotonic()
    with (out/'console.log').open('w') as f:
        result=subprocess.run(['/usr/bin/time','-v','-o',str(out/'host_time.txt'),*command],env=env,stdout=f,stderr=subprocess.STDOUT,cwd=ROOT)
    record.update(host_wall_seconds=time.monotonic()-start,exit_code=result.returncode)
    record['files']={p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in out.iterdir() if p.is_file() and p.name!='manifest.json'}
    (out/'manifest.json').write_text(json.dumps(record,indent=2));print(json.dumps({'label':a.label,'exit':result.returncode,'seconds':record['host_wall_seconds']}),flush=True)
    raise SystemExit(result.returncode)
def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['setup','run']);p.add_argument('--label');p.add_argument('--restore',action='store_true');p.add_argument('--trace',action='store_true');p.add_argument('--boot-cpu',choices=['atomic','kvm'],default='atomic');p.add_argument('--mode',choices=['off','aggregate','trace'],default='aggregate');a=p.parse_args()
    if a.action=='setup':setup()
    else:
        assert a.label;run(a)
if __name__=='__main__':main()
