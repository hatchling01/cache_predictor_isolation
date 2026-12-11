"""Five sequential, aggregate-only checkpoint restores; no setup/build/boot."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import pwd
import resource
import shutil
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
MODES=['P0','P0M','P1','P2','P3']

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    p=argparse.ArgumentParser();p.add_argument('--root-kvm',action='store_true');p.add_argument('--mode',choices=MODES);a=p.parse_args()
    if a.root_kvm:
        u=pwd.getpwnam('USER');assert os.geteuid()==0
        os.setgroups(sorted(set(os.getgrouplist(u.pw_name,u.pw_gid)+[os.stat('/dev/kvm').st_gid])))
        os.setgid(u.pw_gid);os.setuid(u.pw_uid);os.environ.update(HOME=u.pw_dir,USER=u.pw_name,LOGNAME=u.pw_name)
        args=[sys.executable,str(Path(__file__).resolve())]+(['--mode',a.mode] if a.mode else [])
        os.execv(sys.executable,args)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));Path('/proc/self/coredump_filter').write_text('0')
    n=Path.home()/'cache_predictor_isolation';src=n/'simulator/gem5-stage2b';exe=src/'build/X86/gem5.opt'
    cfg=ROOT/'configs/experiments/stage2b/full_system.py';checkpoint=n/'checkpoints/stage2a/post_boot'
    assert (checkpoint/'m5.cpt').is_file()
    component=json.loads((ROOT/'results/processed/stage2b/isolation/component.json').read_text());assert component['status']=='PASS'
    assert sha(src/'src/cpu/pred/isolation_core.hh')==component['production_header_sha256']
    setup=ROOT/'results/raw/stage2a/setup';resources=json.loads((setup/'resources.json').read_text());guest=json.loads((setup/'guest_build.json').read_text());res={r['id']:r for r in resources}
    raw=ROOT/'results/raw/stage2b/isolation';raw.mkdir(parents=True,exist_ok=True)
    source_commit=subprocess.check_output(['git','-C',str(src),'rev-parse','HEAD'],text=True).strip();exe_hash=sha(exe)
    for mode in ([a.mode] if a.mode else MODES):
        out=raw/mode
        if out.exists():raise RuntimeError('Refusing existing output '+str(out))
        out.mkdir();shutil.copyfile(cfg,out/'full_system.py')
        command=[str(exe),'--outdir='+str(out),'--listener-mode=off',str(cfg),'--kernel',res['x86-linux-kernel-5.4.49']['path'],'--disk',res['x86-ubuntu-18.04-img']['path'],'--guest-script',guest['guest_script'],'--checkpoint',str(checkpoint),'--boot-cpu','kvm','--restore','--isolation-mode',mode]
        manifest=dict(command=command,mode='aggregate',isolation_mode=mode,restore=True,seed=5489,source_commit=source_commit,executable_sha256=exe_hash,config_sha256=sha(cfg),binary_sha256=guest['binary_sha256'],guest_script_sha256=guest['guest_script_sha256'],resources=res,start_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),predictor_initialization='fresh zero-initialized original tables/banks on each identical architectural checkpoint restore',checkpoint_compatibility='same SimObjects/serialization; additional unsaved predictor state starts cold; actual restore recorded')
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
        env=os.environ.copy();env.pop('OWNERSHIP_PREFIX',None)
        env.update(OWNERSHIP_SUMMARY=str(out/'ownership'),ISOLATION_PREFIX=str(out/'banks'),STAGE1_MODE='aggregate',STAGE1_PREFIX=str(out/'events'))
        start=time.monotonic()
        with (out/'console.log').open('w') as f:
            run=subprocess.run(['/usr/bin/time','-v','-o',str(out/'host_time.txt'),*command],env=env,stdout=f,stderr=subprocess.STDOUT,cwd=ROOT)
        manifest.update(exit_code=run.returncode,host_wall_seconds=time.monotonic()-start,files={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in out.iterdir() if p.is_file() and p.name!='manifest.json'})
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(dict(mode=mode,exit_code=run.returncode,host_seconds=manifest['host_wall_seconds'])),flush=True)
        if run.returncode:raise SystemExit(run.returncode)
        logs=ROOT/'logs/stage2b/isolation'
        command=['/usr/bin/time','-v','-o',str(logs/(mode+'_analysis.time.txt')),'python3',str(ROOT/'scripts/analysis/validate_isolation.py'),'--mode',mode]
        with (logs/(mode+'_analysis.log')).open('w') as f:check=subprocess.run(command,stdout=f,stderr=subprocess.STDOUT)
        print(json.dumps(dict(mode=mode,analysis_exit=check.returncode)),flush=True)
        if check.returncode:raise SystemExit(check.returncode)

if __name__=='__main__':main()
