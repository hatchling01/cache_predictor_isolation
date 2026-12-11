"""Summarize measured Stage 0 counters, preserving exact source names."""
import csv
import hashlib
import json
from pathlib import Path
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from parse_stats import read_stats

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"results/processed/stage0"
FIG=ROOT/"results/figures/stage0"

def summarize(folder):
    path=folder/"stats.txt"
    blocks=read_stats(path)
    assert len(blocks)==1, "Stage 0 expects one final, whole-process dump"
    raw=blocks[0]
    record={"run":folder.name,"source_sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
    sources={}
    def get(metric,key,required=True):
        if required and key not in raw:
            raise KeyError(f"{folder.name}: missing actual statistic {key}")
        record[metric]=raw.get(key)
        sources[metric]=key if key in raw else None
        return record[metric]
    inst=get("retired_instructions","simInsts")
    cycles=get("cycles","system.cpu.numCycles")
    assert inst>0 and cycles>0
    record["ipc"]=inst/cycles
    record["cpi"]=cycles/inst
    get("reported_ipc","system.cpu.ipc")
    get("reported_cpi","system.cpu.cpi")
    assert abs(record["ipc"]-record["reported_ipc"])<=1e-6
    assert abs(record["cpi"]-record["reported_cpi"])<=1e-6
    get("host_seconds","hostSeconds")
    is_o3=folder.name!="A_hello"
    if is_o3:
        get("branch_mispredictions","system.cpu.branchPred.mispredicted_0::total")
        get("committed_branches","system.cpu.branchPred.committed_0::total")
        get("conditional_predictions_speculative","system.cpu.branchPred.condPredicted")
        conditional_keys=[k for k in raw if re.fullmatch(r"system\.cpu\.branchPred\.committed_0::(?:DirectCond|IndirectCond)",k)]
        assert conditional_keys, "No actual conditional committed counters found"
        record["committed_conditional_branches"]=sum(raw[k] for k in conditional_keys)
        sources["committed_conditional_branches"]=conditional_keys
        record["branch_mpki"]=1000*record["branch_mispredictions"]/inst
    else:
        record.update(branch_mispredictions=None,committed_branches=None,
                      conditional_predictions_speculative=None,
                      committed_conditional_branches=None,branch_mpki=None)
    for label,prefix in [("l1i","system.cpu.icache"),("l1d","system.cpu.dcache"),("l2","system.l2")]:
        get(f"{label}_accesses",prefix+".overallAccesses::total")
        get(f"{label}_misses",prefix+".overallMisses::total")
        get(f"{label}_hits",prefix+".overallHits::total")
        get(f"{label}_replacements",prefix+".replacements")
        record[f"{label}_mpki"]=1000*record[f"{label}_misses"]/inst
        assert record[f"{label}_accesses"]==record[f"{label}_hits"]+record[f"{label}_misses"]
    get("fetch_cache_lines","system.cpu.fetch.cacheLines",required=is_o3)
    get("fetch_icache_squashes","system.cpu.fetch.icacheSquashes",required=False)
    auxiliary={k:v for k,v in raw.items() if any(token.lower() in k.lower() for token in
               ["stall","blockedCycles","fetch.","fetchStats","avgMemAccLat","avgRdQLen","avgWrQLen","avgQLat","avgBusLat","avgMemLat"])}
    if is_o3:
        assert record["branch_mispredictions"]>0
    for label in ("l1i","l1d","l2"):
        assert record[f"{label}_accesses"]>0 and record[f"{label}_misses"]>0
    # Independently match selected raw text lines against parsed values.
    text=path.read_text()
    for key in ("simInsts","system.cpu.numCycles","system.cpu.icache.overallMisses::total"):
        match=re.search(r"^"+re.escape(key)+r"\s+(\S+)",text,re.M)
        assert match and int(match.group(1))==raw[key]
    record["direct_sources"]=sources
    record["memory_fetch_auxiliary_counters"]=auxiliary
    (OUT/f"{folder.name}_all_stats.json").write_text(json.dumps(raw,indent=2,allow_nan=False)+"\n")
    with (OUT/f"{folder.name}_all_stats.csv").open("w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["statistic","value"])
        writer.writerows(raw.items())
    return record

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    FIG.mkdir(parents=True,exist_ok=True)
    folders=sorted(p.parent for p in (ROOT/"results/raw/stage0").glob("*/stats.txt") if not p.parent.name.startswith("failed_"))
    assert folders, "No measured runs"
    records=[summarize(folder) for folder in folders]
    (OUT/"summary.json").write_text(json.dumps(records,indent=2,allow_nan=False)+"\n")
    columns=[k for k in records[0] if k not in ("direct_sources","memory_fetch_auxiliary_counters")]
    with (OUT/"summary.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=columns)
        writer.writeheader()
        writer.writerows({k:r[k] for k in columns} for r in records)
    cache=[r for r in records if r["run"].startswith("D_cache")]
    cache.sort(key=lambda r:r["run"]!="D_cache_8KiB" and (1 if r["run"]=="D_cache_128KiB" else 2))
    fig,axs=plt.subplots(1,2,figsize=(10,4))
    x=list(range(len(cache)))
    for i,label in enumerate(["l1i","l1d","l2"]):
        axs[0].bar([v+(i-1)*.24 for v in x],[r[f"{label}_mpki"] for r in cache],width=.24,label=label.upper())
    axs[0].set_xticks(x,[r["run"].replace("D_cache_","") for r in cache])
    axs[0].set_ylabel("Misses / 1000 retired instructions")
    axs[0].set_xlabel("Validation working set")
    axs[0].legend()
    repeats=[r for r in records if r["run"].startswith("E_branch")]
    axs[1].bar([r["run"] for r in repeats],[r["cycles"] for r in repeats])
    axs[1].set_ylabel("Simulated CPU cycles")
    axs[1].set_title("Three identical cold-start runs")
    fig.suptitle("Stage 0 infrastructure verification — synthetic programs")
    fig.tight_layout()
    fig.savefig(FIG/"stage0_validation.png",dpi=160)
    fig.savefig(FIG/"stage0_validation.svg")
    plt.close(fig)
    print((OUT/"summary.csv").read_text())

if __name__=="__main__":
    main()
