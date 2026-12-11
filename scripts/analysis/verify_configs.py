"""Check actual instantiated gem5 JSON, not just configuration source."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]

def verify(path):
    config=json.loads(path.read_text())
    s=config["system"]
    cpu=s["cpu"]
    assert cpu["type"]=="BaseO3CPU", cpu["type"]
    assert cpu["numThreads"]==1
    assert len(cpu["isa"])==1 and cpu["isa"][0]["type"]=="X86ISA"
    assert "ruby" not in s
    assert s["cache_line_size"]==64
    assert s["mem_mode"]=="timing"
    assert s["clk_domain"]["clock"]==[333], s["clk_domain"]["clock"]
    for c,size in [(cpu["icache"],32768),(cpu["dcache"],32768),(s["l2"],524288)]:
        assert c["size"]==size
        assert c["assoc"]==8
        assert c["replacement_policy"]["type"]=="LRURP"
        assert c.get("prefetcher") is None
    bp=cpu["branchPred"]
    assert bp["type"]=="BranchPredictor"
    assert bp["conditionalBranchPred"]["type"]=="TournamentBP"
    assert bp["conditionalBranchPred"]["localPredictorSize"]==2048
    assert bp["conditionalBranchPred"]["globalPredictorSize"]==8192
    assert bp["conditionalBranchPred"]["choicePredictorSize"]==8192
    assert bp["btb"]["numEntries"]==4096 and bp["ras"]["numEntries"]==16
    assert cpu["decoupledFrontEnd"] is False
    assert s["mem_ctrl"]["dram"]["type"]=="DRAMInterface"
    assert s["mem_ctrl"]["dram"]["tCK"]==833
    assert s["mem_ranges"]==["0:17179869184"]
    assert s["mem_ctrl"]["dram"]["range"]==s["mem_ranges"][0]
    assert s["mem_ctrl"]["dram"]["ranks_per_channel"]==1
    assert s["mem_ctrl"]["dram"]["devices_per_rank"]==16
    assert s["mem_ctrl"]["dram"]["device_size"]==1073741824
    assert config["full_system"] is False
    return {"source":str(path.relative_to(ROOT)),"cpu_type":cpu["type"],
            "clock_period_ticks":333,"l1i_bytes":32768,"l1d_bytes":32768,
            "l2_bytes":524288,"associativity":8,"line_bytes":64,
            "replacement":"LRU","conditional_predictor":"TournamentBP",
            "memory":"DDR4_2400_16x4", "memory_bytes":17179869184,
            "isa":"X86", "mode":"SE", "verified":True}

if __name__=="__main__":
    checked=[verify(p) for p in sorted((ROOT/"results/raw/stage0").glob("*/config.json")) if p.parent.name!="A_hello"]
    assert checked, "No instantiated O3 configurations found"
    out=ROOT/"results/processed/stage0/config_validation.json"
    out.write_text(json.dumps(checked,indent=2)+"\n")
    print(f"Verified {len(checked)} O3 instantiated configurations")
