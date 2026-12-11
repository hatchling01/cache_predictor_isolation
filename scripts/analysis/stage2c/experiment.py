"""Prepare payloads and run new controlled experiments; never rebuild gem5."""
from pathlib import Path
import argparse,base64,datetime,gzip,hashlib,json,os,pwd,resource,shutil,subprocess,sys,threading,time
ROOT=Path(__file__).resolve().parents[3]

def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def expected(c,d,units,seed):
    x=((seed+4093*d)%8191)+1 if c=='C' else 2*(seed+d)+1
    pattern=d^(seed&1);mask=(1<<64)-1
    if c in ['A','B','D']:
        delta=16 if c=='A' else (8 if c=='B' else 1024)*(2+3*pattern)
        return (x+delta*units)&mask
    for _ in range(units):
        state=x&8191;value=x>>16
        for j in range(32):
            bit=((state>>12)^(state>>3)^(state>>2)^state)&1
            state=((state<<1)|bit)&8191
            if bit:value+=j+1
        x=((value&((1<<48)-1))<<16)|state
    return x

def main():
    p=argparse.ArgumentParser();p.add_argument('--root-kvm',action='store_true');p.add_argument('--plan',required=True);a=p.parse_args()
    if a.root_kvm:
        u=pwd.getpwnam('USER');os.setgroups(sorted(set(os.getgrouplist(u.pw_name,u.pw_gid)+[os.stat('/dev/kvm').st_gid])));os.setgid(u.pw_gid);os.setuid(u.pw_uid);os.environ.update(HOME=u.pw_dir,USER=u.pw_name,LOGNAME=u.pw_name)
        os.execv(sys.executable,[sys.executable,str(Path(__file__).resolve()),'--plan',a.plan])
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));Path('/proc/self/coredump_filter').write_text('0')
    n=Path.home()/'cache_predictor_isolation';exe=n/'simulator/gem5-stage2b/build/X86/gem5.opt';meta=json.loads((ROOT/'patches/stage2b/isolation/source.json').read_text());assert sha(exe)==meta['executable_sha256']
    build=json.loads((ROOT/'results/processed/stage2c/workload_build.json').read_text());binary=Path(build['binary']);assert sha(binary)==build['sha256'];encoded=base64.b64encode(binary.read_bytes()).decode()
    cfg=ROOT/'configs/experiments/stage2c/full_system.py';plan=json.loads(Path(a.plan).read_text())
    for case in plan:
        label=case['label'];out=ROOT/'results/raw/stage2c'/label
        if out.exists():raise RuntimeError('Refusing overwrite '+label)
        out.mkdir();c=case['condition'];interval=case['interval_units'];total=case['total_units'];seed=case['seed'];warm=case['warm_units']
        script='''#!/bin/bash
set -eu
T=/sys/kernel/debug/tracing
echo 0 > "$T/tracing_on"
echo > "$T/trace"
echo 4096 > "$T/buffer_size_kb"
echo 1 > "$T/events/sched/sched_switch/enable"
echo 1 > "$T/tracing_on"
base64 -d > /tmp/stage2c <<'PAYLOAD'
'''+encoded+'''\nPAYLOAD
chmod +x /tmp/stage2c
'''+f'm5 exit\n/tmp/stage2c {c} {interval} {total} {seed} {warm} gem5 1\n'+'''echo STAGE2C_GUEST_OK
echo 0 > "$T/tracing_on"
cat "$T/trace" > /tmp/stage2c_sched.txt
m5 writefile /tmp/stage2c_sched.txt scheduler.txt
m5 exit
'''
        payload=out/'payload.sh';payload.write_text(script)
        snapshot=out/'configuration.py';shutil.copyfile(cfg,snapshot)
        key=f'{c}_i{interval}_t{total}_s{seed}_w{warm}'
        point=n/'checkpoints/stage2c/points'/key
        pointlog=ROOT/'results/raw/stage2c/points'/key
        if not (pointlog/'manifest.json').exists():
            if point.exists() or pointlog.exists():raise RuntimeError('Incomplete existing payload preparation '+key)
            point.parent.mkdir(exist_ok=True,parents=True);pointlog.mkdir(parents=True)
            prep=[str(exe),'--outdir='+str(pointlog),'--listener-mode=off',str(snapshot),'--kernel',str(n/'resources/stage2a/vmlinux-5.4.49'),'--disk',str(n/'resources/stage2a/x86-ubuntu.img'),'--guest-script',str(payload),'--checkpoint',str(n/'checkpoints/stage2c/loader'),'--boot-cpu','kvm','--restore','--isolation-mode','P0M','--prepare-payload-checkpoint',str(point)]
            penv=os.environ.copy();penv.pop('OWNERSHIP_PREFIX',None);penv.update(STAGE1_MODE='off',OWNERSHIP_SUMMARY=str(pointlog/'ownership'),ISOLATION_PREFIX=str(pointlog/'banks'))
            before=time.monotonic()
            with (pointlog/'console.log').open('w') as f:pr=subprocess.run(['/usr/bin/time','-v','-o',str(pointlog/'host_time.txt'),*prep],stdout=f,stderr=subprocess.STDOUT,env=penv,cwd=ROOT)
            record=dict(command=prep,exit_code=pr.returncode,host_seconds=time.monotonic()-before,checkpoint=str(point),case=case,predictor_state='never activated; O3 cold')
            if pr.returncode==0:
                assert 'STAGE2C_PAYLOAD_CHECKPOINT_SAVED' in (pointlog/'console.log').read_text()
                assert json.loads((pointlog/'banks.json').read_text())['counts']=={}
                record['checkpoint_files']={str(p.relative_to(point)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in point.rglob('*') if p.is_file()}
            (pointlog/'manifest.json').write_text(json.dumps(record,indent=2));print(json.dumps(dict(prepared=key,exit_code=pr.returncode,host_seconds=record['host_seconds'])),flush=True)
            if pr.returncode:raise SystemExit(pr.returncode)
        proof=json.loads((pointlog/'manifest.json').read_text());assert proof['exit_code']==0 and proof['checkpoint_files']
        command=[str(exe),'--outdir='+str(out),'--listener-mode=off',str(snapshot),'--kernel',str(n/'resources/stage2a/vmlinux-5.4.49'),'--disk',str(n/'resources/stage2a/x86-ubuntu.img'),'--guest-script',str(payload),'--checkpoint',str(point),'--boot-cpu','kvm','--restore','--payload-ready','--isolation-mode',case['mode']]
        manifest=dict(case=case,command=command,executable_sha256=meta['executable_sha256'],source_commit=meta['source_commit'],guest_binary_sha256=build['sha256'],payload_sha256=sha(payload),configuration_sha256=sha(cfg),expected_outputs={str(d):expected(c,d,total,seed) for d in [0,1]},expected_warmup={str(d):expected(c,d,warm,seed) for d in [0,1]},start_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
        manifest['payload_checkpoint']=str(point);manifest['payload_checkpoint_proof']=str(pointlog/'manifest.json')
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2));env=os.environ.copy();env.pop('OWNERSHIP_PREFIX',None);env.update(OWNERSHIP_SUMMARY=str(out/'ownership'),ISOLATION_PREFIX=str(out/'banks'),STAGE1_MODE='trace' if case.get('detailed') else 'aggregate',STAGE1_PREFIX=str(out/'events'))
        streams=[];workers=[];tracehome=None
        if case.get('detailed'):
            tracehome=n/'trace_streams/stage2c'/label;tracehome.mkdir(parents=True)
            env.update(STAGE1_PREFIX=str(tracehome/'events'),OWNERSHIP_PREFIX=str(tracehome/'ownership'),OWNERSHIP_SUMMARY=str(tracehome/'ownership'))
            def compress(fifo,target,record):
                try:
                    digest=hashlib.sha256();size=0
                    with fifo.open('rb') as source,target.open('xb') as raw:
                        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0,compresslevel=6) as stream:
                            while True:
                                chunk=source.read(1024*1024)
                                if not chunk:break
                                digest.update(chunk);size+=len(chunk);stream.write(chunk)
                    record.update(raw_bytes=size,raw_sha256=digest.hexdigest(),gzip_bytes=target.stat().st_size,gzip_sha256=sha(target))
                except Exception as error:record['error']=repr(error)
            for stem,suffix in [('events','.jsonl'),('ownership','.tsv')]:
                fifo=tracehome/(stem+suffix);os.mkfifo(fifo);record=dict(path=stem+suffix+'.gz');streams.append(record)
                worker=threading.Thread(target=compress,args=(fifo,out/record['path'],record),daemon=True);worker.start();workers.append((worker,fifo))
        start=time.monotonic()
        with (out/'console.log').open('w') as f:x=subprocess.run(['/usr/bin/time','-v','-o',str(out/'host_time.txt'),*command],stdout=f,stderr=subprocess.STDOUT,env=env,cwd=ROOT)
        simulation_elapsed=time.monotonic()-start
        if case.get('detailed'):
            for worker,fifo in workers:
                if x.returncode:
                    try:fd=os.open(fifo,os.O_WRONLY|os.O_NONBLOCK);os.close(fd)
                    except OSError:pass
                worker.join(timeout=30)
                if worker.is_alive():raise RuntimeError('trace compressor did not finish')
                fifo.unlink()
            for record in streams:
                if 'error' in record:raise RuntimeError(record['error'])
                with gzip.open(out/record['path'],'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==record['raw_sha256']
                record['lossless_roundtrip_verified']=True
            for name in ['events.counts.json','ownership.counts.json']:
                shutil.copyfile(tracehome/name,out/name)
            manifest['stream_archives']=streams
        manifest.update(exit_code=x.returncode,host_seconds=simulation_elapsed,postprocess_seconds=time.monotonic()-start-simulation_elapsed,files={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in out.iterdir() if p.is_file() and p.name!='manifest.json'})
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(dict(label=label,exit_code=x.returncode,host_seconds=manifest['host_seconds'])),flush=True)
        if x.returncode:raise SystemExit(x.returncode)
        if not case.get('detailed'):
            with (ROOT/'logs/stage2c'/f'{label}_analysis.log').open('w') as f:check=subprocess.run([sys.executable,str(Path(__file__).with_name('analyze.py')),label],stdout=f,stderr=subprocess.STDOUT)
            print(json.dumps(dict(label=label,analysis_exit=check.returncode)),flush=True)
            if check.returncode:raise SystemExit(check.returncode)

if __name__=='__main__':main()
