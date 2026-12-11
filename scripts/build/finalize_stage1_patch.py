from pathlib import Path
import hashlib
import json
import re
import subprocess

root=Path(__file__).resolve().parents[2]
src=Path.home()/"cache_predictor_isolation/simulator/gem5-stage1"
p=src/'src/cpu/o3/fetch.cc'
text=p.read_text()
text=re.sub(r'(Fetch::squashFromCommit\([\s\S]*?recorder\(\).squash\(seq_num, tid, )0(\);)',r'\g<1>1\2',text,count=1)
if text!=p.read_text(): p.write_text(text)
subprocess.run(['git','-C',str(src),'add','src'],check=True)
dirty=subprocess.check_output(['git','-C',str(src),'diff','--cached','--name-only'],text=True).strip()
if dirty:
    subprocess.run(['git','-C',str(src),'-c','user.name=Codex','-c','user.email=codex@local.invalid',
        'commit','-m','Add optional Stage 1 branch, fetch and classic-cache observation'],check=True)
patch=subprocess.check_output(['git','-C',str(src),'diff','--binary','fed0e07e930fecf1e73dce94dd44e69a5bf70c46','HEAD','--','src'])
commit=subprocess.check_output(['git','-C',str(src),'rev-parse','HEAD'],text=True).strip()
target=root/'patches/stage1'/f'gem5_{commit[:12]}.patch'
target.write_bytes(patch)
(root/'patches/stage1/current.json').write_text(json.dumps({'upstream':'fed0e07e930fecf1e73dce94dd44e69a5bf70c46',
    'commit':commit,'patch':str(target.relative_to(root)),'patch_sha256':hashlib.sha256(patch).hexdigest()},indent=2)+'\n')
print(commit,hashlib.sha256(patch).hexdigest())
