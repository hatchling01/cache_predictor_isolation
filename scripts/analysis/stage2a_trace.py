"""Extract bounded existing-flag evidence and losslessly archive its raw stream."""
from pathlib import Path
import gzip,hashlib,json,re,shutil
ROOT=Path(__file__).resolve().parents[2]
folder=ROOT/'results/raw/stage2a/restore_targeted'
manifest=json.loads((folder/'manifest.json').read_text());assert manifest['exit_code']==0
raw=folder/'exec.trace';archive=folder/'exec.trace.gz'
events=json.loads((folder/'host_events.json').read_text())
start=next(e for e in events if e['kind']=='targeted_debug_start')
end=next(e for e in events if e['kind']=='targeted_debug_end')
result={'start_tick':start['tick'],'end_tick':end['tick'],'host_trace_interval_seconds':end['host_since_instantiate_start']-start['host_since_instantiate_start'],'cr3_writes':[],'asid_values':set(),'kernel_macro_records':0,'user_macro_records':0,'micro_records':0,'scope':'First domain-A workend to first domain-B workbegin; execution trace is not a fetch-time owner tag.'}
opener=raw.open if raw.exists() else lambda **kw:gzip.open(archive,'rt')
with opener() as f:
    for line in f:
        m=re.search(r'^(\d+):.*?wrcr\s+cr3,.*?D=(0x[0-9a-f]+).*?CPSeq=(\d+)',line)
        if m:result['cr3_writes'].append({'tick':int(m[1]),'value':m[2],'commit_sequence':int(m[3]),'record':line.strip()})
        m=re.search(r': A(\d+) T0 : (0x[0-9a-f]+)(.*?) :',line)
        if m:
            result['asid_values'].add(int(m[1]))
            if '.' in m[3]:result['micro_records']+=1
            else:result['kernel_macro_records' if int(m[2],16)>=(1<<63) else 'user_macro_records']+=1
result['asid_values']=sorted(result['asid_values'])
if raw.exists():
    with raw.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    assert digest==manifest['files']['exec.trace']['sha256']
    with raw.open('rb') as source,gzip.open(archive,'wb',compresslevel=1) as dest:shutil.copyfileobj(source,dest,1024*1024)
    with gzip.open(archive,'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==digest
    raw.unlink()
with archive.open('rb') as f:compressed_sha=hashlib.file_digest(f,'sha256').hexdigest()
result.update(uncompressed_bytes=manifest['files']['exec.trace']['bytes'],uncompressed_sha256=manifest['files']['exec.trace']['sha256'],gzip_bytes=archive.stat().st_size,gzip_sha256=compressed_sha,archive=str(archive.relative_to(ROOT)))
manifest['files']['exec.trace']['lossless_archive']={'path':'exec.trace.gz','bytes':archive.stat().st_size,'sha256':compressed_sha}
(folder/'manifest.json').write_text(json.dumps(manifest,indent=2))
(ROOT/'results/processed/stage2a/targeted_trace.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
