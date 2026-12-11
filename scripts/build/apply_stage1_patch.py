"""Apply the final saved observer patch only to the dedicated clean worktree."""
from pathlib import Path
import hashlib
import json
import subprocess

root=Path(__file__).resolve().parents[2]
source=Path.home()/'cache_predictor_isolation/simulator/gem5-stage1'
record=json.loads((root/'patches/stage1/current.json').read_text())
patch=root/record['patch']
assert hashlib.sha256(patch.read_bytes()).hexdigest()==record['patch_sha256']
expected=json.loads((root/'environment/stage1_patch_reconstruction.json').read_text())['modified_source_hashes']
if all((source/p).exists() and hashlib.sha256((source/p).read_bytes()).hexdigest()==h for p,h in expected.items()):
    print('Final Stage 1 patched files already match verified source; no edits made.')
else:
    assert subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()==record['upstream']
    assert not subprocess.check_output(['git','-C',str(source),'status','--porcelain'],text=True).strip(), 'Refusing to edit an unclean worktree'
    subprocess.run(['git','-C',str(source),'apply','--check',str(patch)],check=True)
    subprocess.run(['git','-C',str(source),'apply',str(patch)],check=True)
    for p,h in expected.items():
        assert hashlib.sha256((source/p).read_bytes()).hexdigest()==h,p
    print('Applied final Stage 1 patch; all ten source hashes verified.')
