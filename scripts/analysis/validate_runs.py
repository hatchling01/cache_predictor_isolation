"""Validate real workload outputs and repeat architectural counters."""
import json
from pathlib import Path
from parse_stats import read_stats

ROOT=Path(__file__).resolve().parents[2]
EXPECTED={
    "A_hello":"STAGE0_HELLO_OK", "B_hello_o3":"STAGE0_HELLO_OK",
    "C_branch":"STAGE0_BRANCH sum=1750240",
    "D_cache_8KiB":"STAGE0_CACHE bytes=8192 sum=16646144",
    "D_cache_128KiB":"STAGE0_CACHE bytes=131072 sum=268304384",
    "D_cache_2MiB":"STAGE0_CACHE bytes=2097152 sum=4294836224",
    **{f"E_branch_{i}":"STAGE0_BRANCH sum=1750240" for i in range(1,4)},
}

def architectural(stats):
    # Exclude host wallclock/rate/memory metrics; retain all other raw counters,
    # including simulator ticks, rather than comparing only a few selected ones.
    return {k:v for k,v in stats.items() if not k.startswith(("host", "simFreq"))}

def main():
    outputs={}
    stats={}
    for name,expected in EXPECTED.items():
        folder=ROOT/"results/raw/stage0"/name
        console=(folder/"console.log").read_text()
        assert expected in console, f"Incorrect output: {name}"
        assert "cause=exiting with last active thread context code=0" in console, f"Abnormal exit: {name}"
        stats[name]=read_stats(folder/"stats.txt")[-1]
        assert stats[name]["simInsts"]>0
        outputs[name]={"output":expected,"normal_exit":True,"stat_count":len(stats[name])}
    repeats=[architectural(stats[f"E_branch_{i}"]) for i in range(1,4)]
    differences={}
    for k in sorted(set().union(*repeats)):
        values=[s.get(k) for s in repeats]
        if not all(v==values[0] for v in values):
            differences[k]=values
    result={"runs":outputs,"reproducibility":{"runs":3,"compared_counters":len(repeats[0]),
            "identical":not differences,"differences":differences,
            "excluded_prefixes":["host","simFreq"],"host_runtime_compared_as_architecture":False}}
    (ROOT/"results/processed/stage0/validation.json").write_text(json.dumps(result,indent=2)+"\n")
    assert not differences, f"Non-deterministic simulated counters: {list(differences)}"
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
