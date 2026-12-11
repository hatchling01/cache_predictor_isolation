"""Final artifact, trace partition and original-reference integrity checks."""
from pathlib import Path
import gzip
import hashlib
import json
import subprocess
from common import ROOT
from model import CATEGORIES

def sha(path):
    with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    native=Path.home()/'cache_predictor_isolation/simulator'
    subprocess.run(['python3',str(ROOT/'scripts/setup/preserve_stage0.py'),'--verify'],check=True)
    for name in ('gem5','gem5-stage1'):
        assert not subprocess.check_output(['git','-C',str(native/name),'status','--porcelain'],text=True).strip(),name
    ref_sha=sha(native/'gem5/build/X86/gem5.opt'); mod_sha=sha(native/'gem5-stage1/build/X86/gem5.opt')
    assert ref_sha!=mod_sha
    seen_binaries={}; verified_runs=0; stats_hashes={}
    for p in sorted((ROOT/'results/raw/stage1').glob('**/manifest.json')):
        m=json.loads(p.read_text()); folder=p.parent
        if m.get('simulator_exit')!=0: continue
        expected=ref_sha if m['variant']=='reference' else mod_sha
        assert m['executable_sha256']==expected,p
        binary=m['command'][m['command'].index('--binary')+1]
        if binary not in seen_binaries: seen_binaries[binary]=sha(binary)
        assert m['benchmark_sha256']==seen_binaries[binary]
        assert m['config_sha256']==sha(m['configuration'])
        stats_hashes[str((folder/'stats.txt').relative_to(ROOT))]=sha(folder/'stats.txt')
        verified_runs+=1
    partitions=0; metadata_checks=0
    for path in (ROOT/'results/processed/stage1/traces').glob('**/analysis.json'):
        a=json.loads(path.read_text()); relative=path.parent.relative_to(ROOT/'results/processed/stage1/traces')
        folder=ROOT/'results/raw/stage1'/relative
        counts=json.loads((folder/'events.counts.json').read_text())['counts']
        table=a['accounting_records']
        for cache in ('system.cpu.icache','system.cpu.dcache','system.l2'):
            for kind in ('cache_hit','cache_miss','fill','valid_eviction','invalid_allocation','metadata_touch','metadata_reset','invalidate','mshr_allocate','mshr_merge','lower_transaction'):
                selected=[r for r in table if r['scope']=='whole' and r['cache']==cache and r['event']==kind]
                actor=cache+'.tags' if kind.startswith('metadata_') else cache
                total=counts.get(actor+'/'+kind,0)
                assert sum(r['count'] for r in selected)==total,(relative,cache,kind)
                if total:
                    assert {r['category'] for r in selected}==set(CATEGORIES)
                    assert all(r['denominator']==total for r in selected)
                partitions+=1
            for kind in ('metadata_touch','metadata_reset'):
                values=sum(r['count'] for r in a['metadata_value_activity'] if r['scope']=='whole' and r['cache']==cache and r['event']==kind)
                assert values==counts.get(cache+'.tags/'+kind,0)
                metadata_checks+=1
    storage=json.loads((ROOT/'results/processed/stage1/trace_storage.json').read_text())
    for record in storage:
        path=ROOT/record['path']
        assert sha(path)==record['gzip_sha256']
        with gzip.open(path,'rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
        assert digest==record['uncompressed_sha256'],path
    out={'original_stage0_preserved':True,'reference_sha256':ref_sha,'instrumented_sha256':mod_sha,
         'successful_run_manifests_verified':verified_runs,'distinct_benchmark_binaries_verified':len(seen_binaries),
         'event_partition_checks':partitions,'metadata_value_partition_checks':metadata_checks,
         'lossless_trace_hash_checks':len(storage),'stats_sha256':stats_hashes,'all_passed':True}
    (ROOT/'environment/stage1_integrity.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({k:v for k,v in out.items() if k!='stats_sha256'},indent=2))

if __name__=='__main__': main()
