"""Stage 0 SE baseline for gem5 v26.0.0.0; run with gem5.opt."""
import argparse
import os
import m5
from m5.objects import (
    System, SrcClockDomain, VoltageDomain, AddrRange, X86O3CPU,
    X86TimingSimpleCPU, BranchPredictor, TournamentBP, SimpleBTB,
    ReturnAddrStack, SimpleIndirectPredictor, Cache, LRURP,
    L2XBar, SystemXBar, MemCtrl, DDR4_2400_16x4, Process, SEWorkload, Root,
)

m5.core.seedRandom(5489)

p = argparse.ArgumentParser()
p.add_argument("--binary", required=True)
p.add_argument("--cpu", choices=["o3", "timing"], default="o3")
p.add_argument("args", nargs="*")
p.add_argument("--roi", action="store_true")
p.add_argument("--expected-exit", type=int, default=0)
a = p.parse_args()
s = System()
s.exit_on_work_items = a.roi
s.clk_domain = SrcClockDomain(clock="3GHz", voltage_domain=VoltageDomain(voltage="1V"))
s.mem_mode = "timing"
# 16 x 1-GiB devices in one rank: match the selected DDR4 geometry.
s.mem_ranges = [AddrRange("16GiB")]
s.cache_line_size = 64
if a.cpu == "o3":
    s.cpu = X86O3CPU(
        numThreads=1, fetchWidth=4, decodeWidth=4, renameWidth=4,
        decoupledFrontEnd=False,
        dispatchWidth=4, issueWidth=4, wbWidth=4, commitWidth=4,
        numROBEntries=192, LQEntries=32, SQEntries=32,
        fetchBufferSize=64, fetchQueueSize=32,
    )
    # v26 separates the BPU wrapper from its conditional predictor.
    s.cpu.branchPred = BranchPredictor(
        numThreads=1, instShiftAmt=0, speculativeHistUpdate=True,
        requiresBTBHit=False, updateBTBAtSquash=True,
        conditionalBranchPred=TournamentBP(
            localPredictorSize=2048, localCtrBits=2,
            localHistoryTableSize=2048, globalPredictorSize=8192,
            globalCtrBits=2, choicePredictorSize=8192, choiceCtrBits=2,
        ),
        btb=SimpleBTB(numEntries=4096, associativity=1, tagBits=16),
        ras=ReturnAddrStack(numEntries=16),
        indirectBranchPred=SimpleIndirectPredictor(),
    )
else:
    s.cpu = X86TimingSimpleCPU(numThreads=1)

def cache(size, latency, mshrs, read_only=False):
    return Cache(size=size, assoc=8, tag_latency=latency,
                 data_latency=latency, response_latency=latency,
                 mshrs=mshrs, tgts_per_mshr=20, write_buffers=8,
                 is_read_only=read_only, replacement_policy=LRURP())

s.cpu.icache = cache("32KiB", 2, 4, True)
s.cpu.dcache = cache("32KiB", 2, 8)
s.l2 = cache("512KiB", 12, 16)
s.l2bus = L2XBar(width=32)
s.membus = SystemXBar(width=16)
s.cpu.icache_port = s.cpu.icache.cpu_side
s.cpu.dcache_port = s.cpu.dcache.cpu_side
s.cpu.icache.mem_side = s.l2bus.cpu_side_ports
s.cpu.dcache.mem_side = s.l2bus.cpu_side_ports
s.l2bus.mem_side_ports = s.l2.cpu_side
s.l2.mem_side = s.membus.cpu_side_ports
s.cpu.createInterruptController()
s.cpu.interrupts[0].pio = s.membus.mem_side_ports
s.cpu.interrupts[0].int_requestor = s.membus.cpu_side_ports
s.cpu.interrupts[0].int_responder = s.membus.mem_side_ports
# Explicit page-table-walker connections bypass L1 and share the L2 bus.
s.cpu.mmu.connectWalkerPorts(s.l2bus.cpu_side_ports, s.l2bus.cpu_side_ports)
s.system_port = s.membus.cpu_side_ports
s.mem_ctrl = MemCtrl(dram=DDR4_2400_16x4(range=s.mem_ranges[0], ranks_per_channel=1))
s.mem_ctrl.port = s.membus.mem_side_ports
binary = os.path.abspath(a.binary)
s.workload = SEWorkload.init_compatible(binary)
s.cpu.workload = Process(cmd=[binary] + a.args, cwd=os.getcwd(), output=os.environ.get("STAGE1_WORKLOAD_OUT", "cout"), errout=os.environ.get("STAGE1_WORKLOAD_ERR", "cerr"))
s.cpu.createThreads()
root = Root(full_system=False, system=s)
m5.instantiate()
def marker(phase):
    if hasattr(m5.core, "stage1Marker"):
        m5.core.stage1Marker(phase)
    print(f"STAGE1_ROI phase={phase} tick={m5.curTick()}", flush=True)

while True:
    event = m5.simulate()
    if a.roi and event.getCause() == "workbegin":
        marker(0)
        m5.stats.dump()
        m5.stats.reset()
        marker(1)
    elif a.roi and event.getCause() == "workend":
        marker(2)
        m5.stats.dump()
        m5.stats.reset()
        marker(3)
    else:
        print(f"STAGE0_EXIT tick={m5.curTick()} cause={event.getCause()} code={event.getCode()}")
        if event.getCause() != "exiting with last active thread context" or event.getCode() != a.expected_exit:
            raise SystemExit(1)
        break
