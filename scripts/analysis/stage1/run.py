"""Execute reproducible Stage 1 batches without overwriting prior attempts."""
import argparse
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT=Path(__file__).resolve().parents[3]
NATIVE=Path.home()/"cache_predictor_isolation"
REF=NATIVE/"simulator/gem5"
MOD=NATIVE/"simulator/gem5-stage1"
def sha(path):
    with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
hashes={}
def run(name,variant,binary,args=(),roi=False,expected_exit=0,new_config=False):
    out=ROOT/'results/raw/stage1'/name/variant
    if out.exists(): raise RuntimeError(f'Refusing to overwrite {out}')
    out.mkdir(parents=True)
    simulator=REF if variant=='reference' else MOD
    executable=simulator/'build/X86/gem5.opt'
    config=ROOT/('configs/experiments/stage1/baseline.py' if new_config else 'configs/baseline/baseline.py')
    command=[str(executable),'--outdir='+str(out),str(config),'--binary',str(binary)]
    if roi: command+=['--roi']
    if expected_exit: command+=['--expected-exit',str(expected_exit)]
    command+=list(args)
    env=os.environ.copy()
    env['STAGE1_MODE']={'reference':'off','disabled':'off','enabled':'trace','aggregate':'aggregate'}[variant]
    env['STAGE1_PREFIX']=str(out/'events')
    env['STAGE1_WORKLOAD_OUT']=str(out/'workload.stdout')
    env['STAGE1_WORKLOAD_ERR']=str(out/'workload.stderr')
    key=str(executable)
    if key not in hashes: hashes[key]=sha(executable)
    commit=subprocess.check_output(['git','-C',str(simulator),'rev-parse','HEAD'],text=True).strip()
    diff=subprocess.check_output(['git','-C',str(simulator),'diff','fed0e07e930fecf1e73dce94dd44e69a5bf70c46','--','src'])
    # Include the managed observer header even before the source commit is made.
    header=MOD/'src/base/stage1_trace.hh'
    patch_version=hashlib.sha256(diff+(header.read_bytes() if simulator==MOD else b'')).hexdigest()
    record={'name':name,'variant':variant,'source_commit':commit,'upstream_commit':'fed0e07e930fecf1e73dce94dd44e69a5bf70c46',
        'patch_version':patch_version,'executable_sha256':hashes[key],
        'benchmark_sha256':sha(binary),'config_sha256':sha(config),'configuration':str(config),
        'command':command,'random_seed':5489,'output_directory':str(out),
        'mode':env['STAGE1_MODE'],'measurement':'ROI' if roi else 'whole_program',
        'arguments':list(args),'expected_guest_exit':expected_exit,
        'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    (out/'manifest.json').write_text(json.dumps(record,indent=2)+'\n')
    started=time.perf_counter()
    with (out/'console.log').open('w') as f:
        result=subprocess.run(['/usr/bin/time','-v','-o',str(out/'host_time.txt'),*command],
                              env=env,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
    record.update(host_wall_seconds=time.perf_counter()-started,simulator_exit=result.returncode)
    trace=out/'events.jsonl'
    if trace.exists():
        record['trace_uncompressed_bytes']=trace.stat().st_size
        record['trace_sha256']=sha(trace)
        with trace.open('rb') as source,gzip.open(str(trace)+'.gz','wb',compresslevel=1) as dest:
            shutil.copyfileobj(source,dest,1024*1024)
        record['trace_compressed_bytes']=Path(str(trace)+'.gz').stat().st_size
        trace.unlink() # lossless gzip is retained as raw evidence
    (out/'manifest.json').write_text(json.dumps(record,indent=2)+'\n')
    with (ROOT/'results/raw/stage1/manifest.jsonl').open('a') as f: f.write(json.dumps(record)+'\n')
    print(name,variant,'exit',result.returncode,'host seconds',round(record['host_wall_seconds'],3),flush=True)
    result.check_returncode()
    return out

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('batch',choices=['equivalence','directed','directed_v2','applications','probe'])
    parser.add_argument('--label',default='probe_hello')
    a=parser.parse_args()
    if a.batch=='probe':
        run(a.label,'enabled',ROOT/'benchmarks/binaries/hello')
    elif a.batch=='equivalence':
        specs=[('branch','branch',[]),('cache8','cache',['128']),('cache128','cache',['2048']),('cache2048','cache',['32768'])]
        for name,binary,args in specs:
            for variant in ['reference','disabled','aggregate','enabled']:
                run('equivalence/'+name,variant,ROOT/'benchmarks/binaries'/binary,args)
    elif a.batch=='directed':
        for case in 'ABCDEFGH':
            run('directed/'+case,'enabled',ROOT/'benchmarks/binaries/stage1/directed',[case,'gem5'],roi=True,new_config=True)
    elif a.batch=='directed_v2':
        for case in 'GH':
            run('directed_v2/'+case,'enabled',ROOT/'benchmarks/binaries/stage1/directed_v2',[case,'gem5'],roi=True,new_config=True)
    else:
        records=json.loads((ROOT/'benchmarks/source/stage1/application_sources.json').read_text())
        for r in records:
            run('applications/'+r['name'],'aggregate',Path(r['binary']),r['arguments'],expected_exit=r['native_exit'],new_config=True)
if __name__=='__main__': main()
