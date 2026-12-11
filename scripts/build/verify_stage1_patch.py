"""Reconstruct instrumentation source from the saved patch in a clean worktree."""
from pathlib import Path
import hashlib
import json
import subprocess

root=Path(__file__).resolve().parents[2]
native=Path.home()/'cache_predictor_isolation/simulator'
ref=native/'gem5'; mod=native/'gem5-stage1'; fresh=native/'gem5-stage1-rebuild-check'
record=json.loads((root/'patches/stage1/current.json').read_text())
patch=root/record['patch']
assert hashlib.sha256(patch.read_bytes()).hexdigest()==record['patch_sha256']
if not fresh.exists():
    subprocess.run(['git','-C',str(ref),'worktree','add','--detach',str(fresh),record['upstream']],check=True)
if not (fresh/'src/base/stage1_trace.hh').exists():
    subprocess.run(['git','-C',str(fresh),'apply','--check',str(patch)],check=True)
    subprocess.run(['git','-C',str(fresh),'apply',str(patch)],check=True)
paths=subprocess.check_output(['git','-C',str(mod),'diff','--name-only',record['upstream'],record['commit'],'--','src'],text=True).splitlines()
hashes={}
for path in paths:
    actual=hashlib.sha256((mod/path).read_bytes()).hexdigest()
    rebuilt=hashlib.sha256((fresh/path).read_bytes()).hexdigest()
    assert actual==rebuilt,path
    hashes[path]=actual
out={'patch_applies_to_clean_pinned_source':True,'reconstructed_sources_match':True,
     'source_directory':str(fresh),'modified_source_hashes':hashes,
     'second_full_clean_compilation_performed':False,
     'independent_build_command':f'GEM5_STAGE1_SOURCE={fresh} bash scripts/build/build_stage1.sh'}
(root/'environment/stage1_patch_reconstruction.json').write_text(json.dumps(out,indent=2)+'\n')
print('Patch reconstructs all',len(paths),'modified source files exactly in',fresh)
