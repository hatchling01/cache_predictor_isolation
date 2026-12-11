"""Fetch small public upstream MiBench archives, safely retaining provenance."""
from pathlib import Path
import hashlib
import json
import tarfile
import urllib.request

ROOT=Path(__file__).resolve().parents[2]
dest=Path.home()/"cache_predictor_isolation/benchmarks/mibench"
dest.mkdir(parents=True,exist_ok=True)
records=[]
for name in ("automotive","network"):
    url=f"https://vhosts.eecs.umich.edu/mibench/{name}.tar.gz"
    archive=dest/(name+".tar.gz")
    if not archive.exists(): urllib.request.urlretrieve(url,archive)
    assert archive.stat().st_size<10_000_000
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    with tarfile.open(archive) as tar:
        tar.extractall(dest,filter="data")
    records.append({"suite":"MiBench","url":url,"sha256":digest,
        "revision":"Upstream unversioned archive identified by SHA256", "bytes":archive.stat().st_size,
        "directory":str(dest)})
(ROOT/"benchmarks/source/stage1/application_sources.json").write_text(json.dumps(records,indent=2)+"\n")
for p in dest.rglob("*"):
    if p.name in ("LICENSE","COMPILE","Makefile","runme_small.sh"):
        print(p.relative_to(dest))
