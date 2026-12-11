"""Record host feasibility and official resource metadata; fetch pinned artifacts."""
from pathlib import Path
import base64, fcntl, gzip, hashlib, json, os, platform, shutil, subprocess, sys, time, urllib.request
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'results/raw/stage2a/setup'
OUT.mkdir(parents=True,exist_ok=True)
NATIVE=Path.home()/'cache_predictor_isolation'
SRC=NATIVE/'simulator/gem5-stage1'
def main():
    if '--fetch' in sys.argv:
        selection=json.loads((OUT/'resource_selection.json').read_text())
        dest=NATIVE/'resources/stage2a';dest.mkdir(parents=True,exist_ok=True)
        records=[]
        for item in selection['resources']:
            url=item['url'].replace('{url_base}',selection['url_base']).replace('http://','https://')
            target=dest/url.rsplit('/',1)[1];begin=time.monotonic()
            if not target.exists():subprocess.run(['curl','-fL','--retry','2','-o',str(target)+'.part',url],check=True);Path(str(target)+'.part').rename(target)
            compressed_bytes=target.stat().st_size
            if item['is_zipped']:
                unpack=target.with_suffix('')
                if not unpack.exists():
                    with gzip.open(target,'rb') as src,unpack.open('wb') as out:shutil.copyfileobj(src,out,8*1024*1024)
            else:unpack=target
            with unpack.open('rb') as f:digest=hashlib.file_digest(f,'md5').hexdigest()
            assert digest==item['md5sum'],(item['name'],digest)
            with unpack.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
            row={'id':item['name'],'url':url,'download_bytes':compressed_bytes,'unpacked_bytes':unpack.stat().st_size,'path':str(unpack),'md5_verified':digest,'sha256':sha,'fetch_unpack_hash_seconds':time.monotonic()-begin}
            records.append(row);print(json.dumps(row),flush=True)
            (OUT/'resources.json').write_text(json.dumps(records,indent=2))
        return
    host={'kernel':platform.uname()._asdict(),'disk':shutil.disk_usage(NATIVE)._asdict(),'kvm_exists':Path('/dev/kvm').exists()}
    try:
        fd=os.open('/dev/kvm',os.O_RDWR);host['kvm_api']=fcntl.ioctl(fd,0xAE00);os.close(fd)
    except OSError as exc:host['kvm_error']=str(exc)
    (OUT/'host.json').write_text(json.dumps(host,indent=2))
    for rel in ['src/python/gem5/gem5_default_config.py','src/python/gem5/components/boards/x86_board.py','src/python/gem5/components/cachehierarchies/classic/private_l1_private_l2_cache_hierarchy.py']:
        (OUT/Path(rel).name).write_text((SRC/rel).read_text())
    url='https://gem5.googlesource.com/public/gem5-resources/+/refs/heads/stable/resources.json?format=TEXT'
    begin=time.monotonic()
    raw=urllib.request.urlopen(url,timeout=60).read()
    data=json.loads(base64.b64decode(raw))
    (OUT/'official_legacy_catalog.json').write_text(json.dumps(data,indent=2))
    selected=[]
    def walk(x):
        if isinstance(x,dict):
            if x.get('name') in ['x86-linux-kernel-5.4.49','x86-ubuntu-18.04-img']:selected.append(x)
            for v in x.values():walk(v)
        elif isinstance(x,list):
            for v in x:walk(v)
    walk(data)
    result={'catalog_url':url,'catalog_sha256':hashlib.sha256(raw).hexdigest(),'retrieval_seconds':time.monotonic()-begin,'url_base':data.get('url_base'),'resources':selected}
    (OUT/'resource_selection.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(host,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
