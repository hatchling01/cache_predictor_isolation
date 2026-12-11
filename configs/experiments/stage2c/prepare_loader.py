"""Minimal existing-binary Atomic -> O3 X86 Linux feasibility experiment."""
import argparse,json,time
from pathlib import Path
import m5
from m5.params import NULL
from m5.objects import BranchPredictor,TournamentBP,SimpleBTB,ReturnAddrStack,SimpleIndirectPredictor,LRURP,DDR4_2400_16x4
from gem5.components.boards.x86_board import X86Board
from gem5.components.cachehierarchies.classic.private_l1_shared_l2_cache_hierarchy import PrivateL1SharedL2CacheHierarchy
from gem5.components.memory.memory import ChanneledMemory
from gem5.components.processors.simple_switchable_processor import SimpleSwitchableProcessor
from gem5.components.processors.cpu_types import CPUTypes
from gem5.isas import ISA
from gem5.resources.resource import KernelResource,DiskImageResource

p=argparse.ArgumentParser();p.add_argument('--loader-checkpoint',required=True);p.add_argument('--kernel',required=True);p.add_argument('--disk',required=True);p.add_argument('--guest-script',required=True);p.add_argument('--checkpoint',required=True);p.add_argument('--restore',action='store_true');p.add_argument('--targeted-debug',action='store_true');p.add_argument('--boot-cpu',choices=['atomic','kvm'],default='atomic');a=p.parse_args()
m5.core.seedRandom(5489)
class Caches(PrivateL1SharedL2CacheHierarchy):
    def incorporate_cache(self,board):
        super().incorporate_cache(board)
        for c in self.l1icaches+self.l1dcaches+[self.l2cache]:c.replacement_policy=LRURP();c.prefetcher=NULL
        for c in self.l1icaches+self.l1dcaches:c.tag_latency=2;c.data_latency=2;c.response_latency=2;c.write_buffers=8;c.tgts_per_mshr=20
        self.l1icaches[0].mshrs=4;self.l1dcaches[0].mshrs=8
        self.l2cache.tag_latency=12;self.l2cache.data_latency=12;self.l2cache.response_latency=12;self.l2cache.mshrs=16;self.l2cache.write_buffers=8;self.l2cache.tgts_per_mshr=20
cache=Caches(l1i_size='32KiB',l1d_size='32KiB',l2_size='512KiB',l1i_assoc=8,l1d_assoc=8,l2_assoc=8)
processor=SimpleSwitchableProcessor(starting_core_type=CPUTypes.KVM if a.boot_cpu=='kvm' else CPUTypes.ATOMIC,switch_core_type=CPUTypes.O3,num_cores=1,isa=ISA.X86,clk_freq='3GHz')
if a.boot_cpu=='kvm':processor._switchable_cores['start'][0].get_simobject().usePerf=False
cpu=processor._switchable_cores['switch'][0].get_simobject()
cpu.decoupledFrontEnd=False
for name in ['fetchWidth','decodeWidth','renameWidth','dispatchWidth','issueWidth','wbWidth','commitWidth']:setattr(cpu,name,4)
cpu.numROBEntries=192;cpu.LQEntries=32;cpu.SQEntries=32;cpu.fetchBufferSize=64;cpu.fetchQueueSize=32
cpu.branchPred=BranchPredictor(numThreads=1,instShiftAmt=0,speculativeHistUpdate=True,requiresBTBHit=False,updateBTBAtSquash=True,conditionalBranchPred=TournamentBP(localPredictorSize=2048,localCtrBits=2,localHistoryTableSize=2048,globalPredictorSize=8192,globalCtrBits=2,choicePredictorSize=8192,choiceCtrBits=2),btb=SimpleBTB(numEntries=4096,associativity=1,tagBits=16),ras=ReturnAddrStack(numEntries=16),indirectBranchPred=SimpleIndirectPredictor())
# Preserve the original DDR4 geometry, including its 16 GiB one-rank capacity.
class Dram(DDR4_2400_16x4):ranks_per_channel=1
memory=ChanneledMemory(Dram,1,64,size='16GiB')
board=X86Board(clk_freq='3GHz',processor=processor,memory=memory,cache_hierarchy=cache)
board.cache_line_size=64
board.set_kernel_disk_workload(kernel=KernelResource(local_path=a.kernel),disk_image=DiskImageResource(local_path=a.disk,root_partition='1'),readfile=a.guest_script,kernel_args=['earlyprintk=ttyS0','console=ttyS0','lpj=7999923','root={root_value}','rw','mem=512M','nokaslr','nopti','maxcpus=1','random.trust_cpu=off'],exit_on_work_items=True)
board.pc.com_1.device.port=3457
root=board._pre_instantiate()
if a.boot_cpu=='kvm':
    # One hardware core needs no parallel event queues. Avoid a nonzero
    # simQuantum adding 1 ms to every later O3 work-marker exit.
    for obj in root.descendants():obj.eventq_index=0
    root.sim_quantum=0
out=Path(m5.options.outdir);events=[];start=time.monotonic()
def record(kind,**fields):
    row={'kind':kind,'tick':int(m5.curTick()),'host_since_instantiate_start':time.monotonic()-start,**fields};events.append(row);print('STAGE2A '+json.dumps(row),flush=True);(out/'host_events.json').write_text(json.dumps(events,indent=2))
m5.instantiate(a.checkpoint)
m5.simulate(0)
import socket
client=socket.create_connection(('127.0.0.1',3457),timeout=10)
client.sendall(b"if command -v pkill >/dev/null && command -v pgrep >/dev/null; then pkill -9 -x 's2a-[AB]'; sleep 0.1; if ! pgrep -x 's2a-[AB]'; then echo STAGE2C_LOADER_READY; m5 exit; m5 readfile > /tmp/stage2c_payload; bash /tmp/stage2c_payload; fi; fi\n")
n=0
for attempt in range(30):
    event=m5.simulate(1000000000000)
    print('LOADER_EVENT',event.getCause(),event.getCode(),flush=True)
    if event.getCause()=='m5_exit instruction encountered':
        n+=1
        if n==2:
            assert "STAGE2C_LOADER_READY" in (out/"board.pc.com_1.device").read_text()
            assert not Path(a.loader_checkpoint).exists()
            m5.checkpoint(a.loader_checkpoint)
            print('LOADER_CHECKPOINT_SAVED',flush=True)
            break
else:raise RuntimeError('loader checkpoint not reached')
