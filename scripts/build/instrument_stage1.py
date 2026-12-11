"""Apply checked substitutions exclusively to the dedicated Stage 1 worktree."""
from pathlib import Path
import shutil
import re

ROOT=Path(__file__).resolve().parents[2]
SRC=Path.home()/"cache_predictor_isolation/simulator/gem5-stage1"
REF=Path.home()/"cache_predictor_isolation/simulator/gem5"
assert SRC!=REF and (SRC/".git").exists()
def edit(name,old,new,count=1):
    p=SRC/name
    text=p.read_text()
    assert text.count(old)==count,(name,old[:80],text.count(old))
    p.write_text(text.replace(old,new))
def include(name):
    p=SRC/name
    text=p.read_text()
    marker='namespace gem5\n'
    assert marker in text
    text=text.replace(marker,'#include "base/stage1_trace.hh"\n\n'+marker,1)
    p.write_text(text)

shutil.copyfile(ROOT/"patches/stage1/stage1_trace.hh",SRC/"src/base/stage1_trace.hh")
files=["src/cpu/pred/bpred_unit.cc","src/cpu/o3/iew.cc","src/cpu/o3/fetch.cc",
       "src/cpu/o3/commit.cc","src/mem/cache/base.hh","src/mem/cache/base.cc",
       "src/mem/cache/tags/base_set_assoc.hh","src/python/pybind11/core.cc"]
for f in files+["src/mem/cache/replacement_policies/lru_rp.hh"]:
    shutil.copyfile(REF/f,SRC/f)
for f in files: include(f)
edit("src/cpu/o3/fetch.cc", '#include "base/stage1_trace.hh"', '#include "base/stage1_trace.hh"\n#include "arch/x86/pcstate.hh"')
edit("src/python/pybind11/core.cc", '.def("seedRandom", [](uint64_t seed) { Random::reseedAll(seed); })',
'''.def("seedRandom", [](uint64_t seed) { Random::reseedAll(seed); })
        .def("stage1Marker", [](uint64_t phase) {
            if (stage1::on()) stage1::recorder().event("roi_marker","cpu",{{"phase",phase}});
        })''')
edit("src/cpu/pred/bpred_unit.cc", "    return Prediction{\n        .taken = hist->predTaken,",
'''    if (stage1::on()) stage1::recorder().predict(seqNum, tid, hist->pc,
        hist->predTaken, hist->target->instAddr(), hist->inst->isCondCtrl(),
        hist->condPred, hist->btbHit);
    return Prediction{
        .taken = hist->predTaken,''')
edit("src/cpu/pred/bpred_unit.cc", "    stats.committed[tid][hist->type]++;",
'''    if (stage1::on()) stage1::recorder().close(hist->seqNum, tid, "branch_commit");
    stats.committed[tid][hist->type]++;''')
edit("src/cpu/pred/bpred_unit.cc", "    stats.squashes[tid][history->type]++;",
'''    if (stage1::on()) stage1::recorder().close(history->seqNum, tid, "branch_discard");
    stats.squashes[tid][history->type]++;''')
edit("src/cpu/pred/bpred_unit.cc", "    // Now that we know that a branch was mispredicted, we need to undo",
'''    if (stage1::on()) {
        stage1::recorder().event("branch_recovery", "cpu", {
            {"seq",squashed_sn},{"tid",tid},{"taken",actually_taken},
            {"target",corr_target.instAddr()},{"from_commit_feedback",from_commit}});
        stage1::recorder().active.erase({tid,squashed_sn});
    }
    // Now that we know that a branch was mispredicted, we need to undo''')
edit("src/cpu/o3/iew.cc", "        updateExeInstStats(inst);",
'''        if (stage1::on() && inst->isControl() && inst->isExecuted() &&
            inst->getFault() == NoFault) {
            auto actual = inst->pcState().clone();
            inst->staticInst->advancePC(*actual);
            stage1::recorder().resolve(inst->seqNum, inst->threadNumber,
                inst->pcState().instAddr(), inst->pcState().branching(),
                actual->instAddr(), inst->mispredicted(),
                cpu->tcBase(inst->threadNumber)->contextId());
            delete actual;
        }
        updateExeInstStats(inst);''')
edit("src/cpu/o3/fetch.cc", "    mem_req->taskId(cpu->taskId());",
'''    mem_req->taskId(cpu->taskId());
    if (stage1::on()) stage1::recorder().issue(mem_req, tid, pc);''')
edit("src/cpu/o3/fetch.cc", "        ++fetchStats.icacheSquashes;",
'''        if (stage1::on()) stage1::recorder().response(pkt->req, tid, false);
        ++fetchStats.icacheSquashes;''')
edit("src/cpu/o3/fetch.cc", "    memcpy(fetchBuffer[tid], pkt->getConstPtr<uint8_t>(), fetchBufferSize);",
'''    if (stage1::on()) stage1::recorder().response(pkt->req, tid, true);
    memcpy(fetchBuffer[tid], pkt->getConstPtr<uint8_t>(), fetchBufferSize);''')
edit("src/cpu/o3/fetch.cc", "    InstSeqNum seq = cpu->getAndIncrementInstSeq();",
'''    InstSeqNum seq = cpu->getAndIncrementInstSeq();
    if (stage1::on()) stage1::recorder().instruction(seq, tid, this_pc.instAddr(),
        this_pc.as<X86ISA::PCState>().size());''')
edit("src/cpu/o3/fetch.cc", "    doSquash(new_pc, squashInst, tid);",
'''    if (stage1::on()) stage1::recorder().squash(seq_num, tid, 0);
    doSquash(new_pc, squashInst, tid);''',2)
edit("src/cpu/o3/commit.cc", "    rob->retireHead(tid);",
'''    if (stage1::on()) stage1::recorder().retire(head_inst->seqNum, tid,
        head_inst->pcState().instAddr(),
        !head_inst->isMicroop() || head_inst->isLastMicroop());
    rob->retireHead(tid);''')
edit("src/mem/cache/base.hh", "        stats.cmdStats(pkt).misses[pkt->req->requestorId()]++;",
'''        if (stage1::on()) stage1::cache("cache_miss",name(),pkt->req,pkt->getBlockAddr(blkSize));
        stats.cmdStats(pkt).misses[pkt->req->requestorId()]++;''')
edit("src/mem/cache/base.hh", "        stats.cmdStats(pkt).hits[pkt->req->requestorId()]++;",
'''        if (stage1::on()) stage1::cache("cache_hit",name(),pkt->req,pkt->getBlockAddr(blkSize));
        stats.cmdStats(pkt).hits[pkt->req->requestorId()]++;''')
edit("src/mem/cache/base.cc", "                mshr->allocateTarget(pkt, forward_time, order++,",
'''                if (stage1::on()) stage1::recorder().event("mshr_merge",name(),{
                    {"rid",stage1::recorder().id(pkt->req)},
                    {"leader",stage1::recorder().id(mshr->getTarget()->pkt->req)},
                    {"line",pkt->getBlockAddr(blkSize)}});
                mshr->allocateTarget(pkt, forward_time, order++,''')
edit("src/mem/cache/base.cc", "            allocateMissBuffer(pkt, forward_time);",
'''            if (stage1::on()) stage1::cache("mshr_allocate",name(),pkt->req,pkt->getBlockAddr(blkSize));
            allocateMissBuffer(pkt, forward_time);''')
edit("src/mem/cache/base.cc", "BaseCache::recvTimingResp(PacketPtr pkt)\n{",
'''BaseCache::recvTimingResp(PacketPtr pkt)
{
    if (stage1::on()) stage1::cache("cache_response",name(),pkt->req,pkt->getBlockAddr(blkSize));''')
edit("src/mem/cache/base.cc", "    // When handling a fill, we should have no writes to this line.",
'''    if (stage1::on()) stage1::recorder().event("fill",name(),{
        {"rid",stage1::recorder().id(pkt->req)},{"line",pkt->getBlockAddr(blkSize)},
        {"existing",has_old_data},{"allocate",allocate}});
    // When handling a fill, we should have no writes to this line.''')
edit("src/mem/cache/base.cc", "    // Try to evict blocks; if it fails, give up on allocation",
'''    const bool stage1_valid = stage1::on() && victim->isValid();
    const Addr stage1_victim = stage1_valid ? regenerateBlkAddr(victim) : 0;
    if (stage1::on()) stage1::recorder().event("victim_candidate",name(),{
        {"rid",stage1::recorder().id(pkt->req)},{"line",pkt->getBlockAddr(blkSize)},
        {"victim",stage1_victim},{"valid",stage1_valid},
        {"set",victim->getSet()},{"way",victim->getWay()}});
    // Try to evict blocks; if it fails, give up on allocation''')
edit("src/mem/cache/base.cc", "    tags->insertBlock(pkt, victim);",
'''    tags->insertBlock(pkt, victim);
    if (stage1::on()) stage1::recorder().event(stage1_valid ? "valid_eviction" : "invalid_allocation",name(),{
        {"rid",stage1::recorder().id(pkt->req)},{"line",pkt->getBlockAddr(blkSize)},
        {"victim",stage1_victim},{"set",victim->getSet()},{"way",victim->getWay()}});''')
edit("src/mem/cache/base.cc", "    // If block is still marked as prefetched, then it hasn't been used",
'''    if (stage1::on()) stage1::recorder().event("invalidate",name(),{
        {"line",blk->isValid() ? regenerateBlkAddr(blk) : 0},{"valid",blk->isValid()}});
    // If block is still marked as prefetched, then it hasn't been used''')
edit("src/mem/cache/base.cc", "        // As part of the call to sendTimingReq the packet is",
'''        if (stage1::on()) stage1::cache("lower_transaction",name(),tgt_pkt->req,tgt_pkt->getBlockAddr(blkSize));
        // As part of the call to sendTimingReq the packet is''')
# Read-only LRU accessor, with no new replacement policy or state updates.
edit("src/mem/cache/replacement_policies/lru_rp.hh", "    typedef LRURPParams Params;",
'''    static uint64_t stage1Stamp(const std::shared_ptr<ReplacementData>& data) {
        return std::static_pointer_cast<LRUReplData>(data)->lastTouchTick;
    }
    typedef LRURPParams Params;''')
edit("src/mem/cache/tags/base_set_assoc.hh", '#include "base/logging.hh"',
'''#include "base/logging.hh"
#include "mem/cache/replacement_policies/lru_rp.hh"''')
edit("src/mem/cache/tags/base_set_assoc.hh", "            replacementPolicy->touch(blk->replacementData, pkt);",
'''            const bool stage1_lru = stage1::on() && dynamic_cast<replacement_policy::LRU*>(replacementPolicy);
            const auto stage1_before = stage1_lru ? replacement_policy::LRU::stage1Stamp(blk->replacementData) : 0;
            replacementPolicy->touch(blk->replacementData, pkt);
            if (stage1::on()) stage1::recorder().event("metadata_touch",name(),{
                {"rid",stage1::recorder().id(pkt->req)},{"line",pkt->getBlockAddr(blkSize)},
                {"set",blk->getSet()},{"way",blk->getWay()},{"known_lru",stage1_lru},
                {"before",stage1_before},{"after",stage1_lru ? replacement_policy::LRU::stage1Stamp(blk->replacementData) : 0}});''')
edit("src/mem/cache/tags/base_set_assoc.hh", "        replacementPolicy->reset(blk->replacementData, pkt);",
'''        const bool stage1_lru = stage1::on() && dynamic_cast<replacement_policy::LRU*>(replacementPolicy);
        const auto stage1_before = stage1_lru ? replacement_policy::LRU::stage1Stamp(blk->replacementData) : 0;
        replacementPolicy->reset(blk->replacementData, pkt);
        if (stage1::on()) stage1::recorder().event("metadata_reset",name(),{
            {"rid",stage1::recorder().id(pkt->req)},{"line",pkt->getBlockAddr(blkSize)},
            {"set",blk->getSet()},{"way",blk->getWay()},{"known_lru",stage1_lru},
            {"before",stage1_before},{"after",stage1_lru ? replacement_policy::LRU::stage1Stamp(blk->replacementData) : 0}});''')
p=SRC/"src/cpu/o3/fetch.cc"
text,n=re.subn(r'(Fetch::squashFromCommit\([\s\S]*?recorder\(\).squash\(seq_num, tid, )0(\);)',r'\g<1>1\2',p.read_text(),count=1)
assert n==1
p.write_text(text)
print("Instrumented worktree only:",SRC)
