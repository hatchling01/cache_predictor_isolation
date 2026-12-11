from pathlib import Path
import hashlib
import json
import subprocess
import sys
root=Path(__file__).resolve().parents[2]
ref=Path.home()/"cache_predictor_isolation/simulator/gem5"
target=root/'environment/stage1_reference_manifest.json'
def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
if '--verify' in sys.argv:
    record=json.loads(target.read_text())
    for name,digest in record['project_files'].items(): assert sha(root/name)==digest,name
    assert sha(ref/'build/X86/gem5.opt')==record['executable_sha256']
    assert not subprocess.check_output(['git','-C',str(ref),'status','--porcelain'],text=True).strip()
    print('All original project artifacts and reference executable remain byte-identical')
else:
    assert not target.exists(),'Refusing to overwrite preservation manifest'
    files=subprocess.check_output(['git','-C',str(root),'ls-tree','-r','--name-only','aabcb59'],text=True).splitlines()
    record={'project_commit':'aabcb59','upstream_commit':'fed0e07e930fecf1e73dce94dd44e69a5bf70c46',
            'executable':str(ref/'build/X86/gem5.opt'),'executable_sha256':sha(ref/'build/X86/gem5.opt'),
            'project_files':{name:sha(root/name) for name in files}}
    target.write_text(json.dumps(record,indent=2)+'\n')
    print('Preserved hashes for',len(files),'Stage 0 project files')
