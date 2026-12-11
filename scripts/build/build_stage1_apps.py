from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import difflib

root=Path(__file__).resolve().parents[2]
src=Path.home()/"cache_predictor_isolation/benchmarks/mibench-git"
revision=subprocess.check_output(['git','-C',str(src),'rev-parse','HEAD'],text=True).strip()
assert revision=='0f3cbcf6b3d589a2b0753cfb9289ddf40b6b9ed8'
bin=root/'benchmarks/binaries/stage1'
native=root/'logs/stage1/native'
licenses=root/'benchmarks/source/stage1/licenses'
licenses.mkdir(exist_ok=True)
specs=[('qsort','automotive/qsort',['qsort_small.c'],'input_small.dat'),
       ('dijkstra','network/dijkstra',['dijkstra_small.c'],'input.dat'),
       ('patricia','network/patricia',['patricia.c','patricia_test.c'],'small.udp')]
records=[]
for name,directory,files,inputname in specs:
    work=src/directory
    sources=[str(work/f) for f in files]
    if name=='patricia':
        portable=root/'benchmarks/source/stage1/portable'
        portable.mkdir(exist_ok=True)
        old=(work/'patricia_test.c').read_text()
        new=old.replace('#include <rpc/rpc.h>','/* Removed unused obsolete RPC header; no RPC API is called. */')
        (portable/'patricia_test.c').write_text(new)
        patch=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/network/patricia/patricia_test.c',tofile='b/network/patricia/patricia_test.c'))
        (root/'patches/stage1/mibench_unused_rpc.patch').write_text(patch)
        sources=[str(work/'patricia.c'),str(portable/'patricia_test.c')]
    command=['gcc','-O2','-static','-march=x86-64','-fno-pie','-no-pie','-fcommon','-I'+str(work),*sources,'-lm','-o',str(bin/name)]
    result=subprocess.run(command,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log=root/f'logs/stage1/{name}_build.log'
    if log.exists() and 'fatal error: rpc/rpc.h' in log.read_text():
        shutil.copyfile(log,root/f'logs/stage1/{name}_build_failed_rpc.log')
    log.write_text(result.stdout)
    result.check_returncode()
    args=[str(bin/name),str(work/inputname)]
    output=subprocess.run(args,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
    (native/f'{name}.stdout').write_text(output.stdout)
    (native/f'{name}.stderr').write_text(output.stderr)
    assert output.returncode==(1 if name=='patricia' else 0),(name,output.returncode)
    shutil.copyfile(work/'LICENSE',licenses/f'{name}.LICENSE')
    record={'name':name,'suite':'MiBench','repository':'https://github.com/embecosm/mibench',
            'revision':revision,'compile_command':command,'arguments':args[1:],
            'binary':str(bin/name),'binary_sha256':hashlib.sha256((bin/name).read_bytes()).hexdigest(),
            'input_sha256':hashlib.sha256((work/inputname).read_bytes()).hexdigest(),
            'native_stdout_sha256':hashlib.sha256(output.stdout.encode()).hexdigest(),
            'native_exit':output.returncode,'stdout_bytes':len(output.stdout)}
    records.append(record)
    print(name,'native exit',output.returncode,'output bytes',len(output.stdout))
(root/'benchmarks/source/stage1/application_sources.json').write_text(json.dumps(records,indent=2)+'\n')
