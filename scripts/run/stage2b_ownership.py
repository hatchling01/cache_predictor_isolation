"""One ownership-only restore using the unchanged Stage 2A configuration."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import pwd
import shutil
import subprocess
import sys
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2]

def main():
    p=argparse.ArgumentParser();p.add_argument('--root-kvm',action='store_true');p.add_argument('--label',required=True)
    a=p.parse_args()
    if a.root_kvm:
        user=pwd.getpwnam('USER');assert os.geteuid()==0
        os.setgroups(sorted(set(os.getgrouplist(user.pw_name,user.pw_gid)+[os.stat('/dev/kvm').st_gid])))
        os.setgid(user.pw_gid);os.setuid(user.pw_uid)
        os.environ.update(HOME=user.pw_dir,USER=user.pw_name,LOGNAME=user.pw_name)
        # Re-exec after dropping privilege, as the validated Stage 2A launcher
        # does, so /proc/self metadata belongs to the ordinary user.
        os.execv(sys.executable,[sys.executable,str(Path(__file__).resolve()),'--label',a.label])
    native=Path.home()/'cache_predictor_isolation'
    src=native/'simulator/gem5-stage2b'
    raw=ROOT/'results/raw/stage2b/ownership'
    raw.mkdir(parents=True,exist_ok=True)
    out=raw/a.label
    if out.exists():raise RuntimeError('Refusing existing run label')
    # Original SimObjects, parameters and serialization are unchanged. The
    # observer adds only process-local C++ maps, initially empty on restore.
    # Confirm configuration identity and checkpoint schema before attempting
    # actual deserialization. Completion and equivalence validate compatibility.
    cfg=ROOT/'configs/experiments/stage2a/full_system.py'
    old=json.loads((ROOT/'results/raw/stage2a/restore_targeted/manifest.json').read_text())
    assert hashlib.sha256(cfg.read_bytes()).hexdigest()==old['config_sha256']
    checkpoint=native/'checkpoints/stage2a/post_boot'
    assert (checkpoint/'m5.cpt').is_file()
    setup=raw/'setup';setup.mkdir(exist_ok=True)
    for name in ['resources.json','guest_build.json']:
        target=setup/name;original=ROOT/'results/raw/stage2a/setup'/name
        if target.exists():assert target.read_bytes()==original.read_bytes()
        else:shutil.copyfile(original,target)
    spec=importlib.util.spec_from_file_location('stage2a_runner',ROOT/'scripts/run/stage2a.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.SRC=src;module.RAW=raw
    os.environ['OWNERSHIP_PREFIX']=str(out/'ownership')
    args=SimpleNamespace(label=a.label,restore=True,trace=False,boot_cpu='kvm',mode='aggregate')
    patch=subprocess.check_output(['git','-C',str(src),'diff',
                                   '6beab15986c8198fadbc4c7fb0eb1d6ba6b72242','--','src'])
    changed=set(subprocess.check_output(['git','-C',str(src),'diff','--name-only',
                  '6beab15986c8198fadbc4c7fb0eb1d6ba6b72242','--','src'],text=True).splitlines())
    assert changed=={'src/base/ownership_observer.hh','src/cpu/o3/bac.cc','src/cpu/o3/iew.cc',
                     'src/cpu/pred/bpred_unit.cc','src/sim/pseudo_inst.cc'},changed
    try:module.run(args)
    except SystemExit as e:
        manifest=out/'manifest.json';data=json.loads(manifest.read_text())
        data.update(observer_enabled=True,observer_source_diff_sha256=hashlib.sha256(patch).hexdigest(),
                    ownership_mechanism='online workbegin domain/CR3 registration; PID independently validated by guest ftrace',
                    checkpoint_preflight='unchanged SimObject/config/serialization schema; actual restore outcome recorded',
                    project_base='ab872cf')
        manifest.write_text(json.dumps(data,indent=2))
        raise SystemExit(e.code)

if __name__=='__main__':main()
