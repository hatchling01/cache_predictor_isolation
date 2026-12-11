"""Save release-specific source evidence without altering simulator source."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
SRC = Path.home() / "cache_predictor_isolation/simulator/gem5"
queries = {
    "src/cpu/pred/BranchPredictor.py": r"class |Param\.|speculative|squash",
    "src/cpu/pred/bpred_unit.cc": r"BPredUnit::|condPred|predHist|squash|tid|conditional",
    "src/cpu/pred/tournament.cc": r"TournamentBP::|globalHistory|localHistory|squashed",
    "src/cpu/pred/simple_btb.cc": r"SimpleBTB::|tid",
    "src/cpu/pred/ras.cc": r"ReturnAddrStack::",
    "src/cpu/o3/fetch.cc": r"Fetch::|fetchCacheLine|sendTimingReq|branchPred|squash|cacheBlocked",
    "src/cpu/o3/bac.cc": r"BAC::|branchPred|predict|squash",
    "src/cpu/o3/BaseO3CPU.py": r"decoupled|branchPred|fetchWidth|numROBEntries|squashWidth|IQ",
    "src/cpu/o3/iew.cc": r"squashDueToBranch|mispredicted|branchMispredict",
    "src/cpu/o3/commit.cc": r"branchPred|squash|doneSeqNum",
    "src/cpu/o3/cpu.cc": r"CPU::(suspendContext|activateContext|takeOverFrom|switchOut|insertThread|removeThread)",
    "src/cpu/o3/thread_context.cc": r"ThreadContext::|takeOverFrom|contextId",
    "src/mem/cache/base.cc": r"BaseCache::(access|handleFill|allocateBlock|evictBlock|recvTimingResp|handleTimingReqMiss)|findVictim|insertBlock|invalidateBlock",
    "src/mem/cache/cache.cc": r"Cache::(access|recvTimingReq|handleTimingReqMiss)|handleFill|allocateBlock",
    "src/mem/cache/tags/base_set_assoc.hh": r"accessBlock|insertBlock|findVictim|touch|reset|invalidate|getVictim",
    "src/mem/cache/replacement_policies/ReplacementPolicies.py": r"class |btp|replacement_policy|constituency|team_size",
    "src/mem/cache/replacement_policies/lru_rp.cc": r"LRU::|lastTouchTick",
    "src/mem/cache/replacement_policies/fifo_rp.cc": r"FIFO::|tickInserted",
    "src/mem/cache/replacement_policies/brrip_rp.cc": r"BRRIP::|rrpv",
    "src/mem/cache/replacement_policies/dueling_rp.cc": r"Dueling::|sample|winner",
    "src/cpu/thread_context.hh": r"contextId|threadId|activate|suspend|takeOverFrom",
    "src/sim/syscall_emul.cc": r"clone|execve|futex|exit|suspend|activate",
}
out=[]
for filename, pattern in queries.items():
    p=SRC/filename
    out.append(f"\n### {filename}\n")
    if not p.exists():
        out.append("FILE NOT PRESENT\n")
        continue
    for n,line in enumerate(p.read_text().splitlines(),1):
        if re.search(pattern,line):
            out.append(f"{n}: {line}\n")
(ROOT/"experiments/stage0/source_evidence.txt").write_text("".join(out))
print("Saved source evidence:", len(out), "matching lines")
