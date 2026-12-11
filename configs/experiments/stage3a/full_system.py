"""Minimal existing-binary Atomic -> O3 X86 Linux feasibility experiment."""
import argparse,json,time
from pathlib import Path
import m5
from m5.params import NULL
from m5.objects import BranchPredictor,TournamentBP,SimpleBTB,ReturnAddrStack,SimpleIndirectPredictor,LRURP,RRIPRP,DDR4_2400_16x4
from gem5.components.boards.x86_board import X86Board
from gem5.components.cachehierarchies.classic.private_l1_shared_l2_cache_hierarchy import PrivateL1SharedL2CacheHierarchy
from gem5.components.memory.memory import ChanneledMemory
from gem5.components.processors.simple_switchable_processor import SimpleSwitchableProcessor
from gem5.components.processors.cpu_types import CPUTypes
from gem5.isas import ISA
from gem5.resources.resource import KernelResource,DiskImageResource

p=argparse.ArgumentParser();p.add_argument('--payload-ready',action='store_true');p.add_argument('--prepare-payload-checkpoint');p.add_argument('--kernel',required=True);p.add_argument('--disk',required=True);p.add_argument('--guest-script',required=True);p.add_argument('--checkpoint',required=True);p.add_argument('--restore',action='store_true');p.add_argument('--targeted-debug',action='store_true');p.add_argument('--boot-cpu',choices=['atomic','kvm'],default='atomic');p.add_argument('--isolation-mode',choices=['P0','P0M','P1','P2','P3'],required=True);a=p.parse_args()
m5.core.seedRandom(5489)
class Caches(PrivateL1SharedL2CacheHierarchy):
    def incorporate_cache(self,board):
        super().incorporate_cache(board)
        for c in self.l1icaches+self.l1dcaches+[self.l2cache]:c.replacement_policy=LRURP();c.prefetcher=NULL
        for c in self.l1icaches:c.replacement_policy=RRIPRP(num_bits=2,hit_priority=False,btp=100)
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
cpu.branchPred=BranchPredictor(numThreads=1,instShiftAmt=0,speculativeHistUpdate=True,requiresBTBHit=False,updateBTBAtSquash=True,conditionalBranchPred=TournamentBP(isolationMode=a.isolation_mode,localPredictorSize=2048,localCtrBits=2,localHistoryTableSize=2048,globalPredictorSize=8192,globalCtrBits=2,choicePredictorSize=8192,choiceCtrBits=2),btb=SimpleBTB(numEntries=4096,associativity=1,tagBits=16),ras=ReturnAddrStack(numEntries=16),indirectBranchPred=SimpleIndirectPredictor())
# Preserve the original DDR4 geometry, including its 16 GiB one-rank capacity.
class Dram(DDR4_2400_16x4):ranks_per_channel=1
memory=ChanneledMemory(Dram,1,64,size='16GiB')
board=X86Board(clk_freq='3GHz',processor=processor,memory=memory,cache_hierarchy=cache)
board.cache_line_size=64
board.set_kernel_disk_workload(kernel=KernelResource(local_path=a.kernel),disk_image=DiskImageResource(local_path=a.disk,root_partition='1'),readfile=a.guest_script,kernel_args=['earlyprintk=ttyS0','console=ttyS0','lpj=7999923','root={root_value}','rw','mem=512M','nokaslr','nopti','maxcpus=1','random.trust_cpu=off'],exit_on_work_items=True)
root=board._pre_instantiate()
if a.boot_cpu=='kvm':
    # One hardware core needs no parallel event queues. Avoid a nonzero
    # simQuantum adding 1 ms to every later O3 work-marker exit.
    for obj in root.descendants():obj.eventq_index=0
    root.sim_quantum=0
out=Path(m5.options.outdir)
import math
from _m5 import stats as native_stats
m5.instantiate(a.checkpoint)
m5.simulate(0)
if not a.payload_ready:
    ready=m5.simulate(50000000000)
    assert ready.getCause()=='m5_exit instruction encountered',ready.getCause()
    if a.prepare_payload_checkpoint:
        assert not Path(a.prepare_payload_checkpoint).exists()
        m5.checkpoint(a.prepare_payload_checkpoint)
        print('STAGE2C_PAYLOAD_CHECKPOINT_SAVED',flush=True)
        raise SystemExit(0)
processor.switch()
m5.stats.reset()
infos=[]
def walk(g,prefix=''):
    for name,child in g.getStatGroups().items():
        path=(prefix+'.'+name).strip('.')
        for stat in child.getStats():
            key=path+'.'+stat.name
            if path.startswith(('board.processor.switch.core','board.cache_hierarchy')):
                wanted=('numInsts','numUserInsts','numCycles','cond','mispred','Mispred','targetWrong','corrected','lookups','overall','demand','replacement','evict','blocked','stall','Stall','Cycles')
                if any(word in stat.name for word in wanted):infos.append((key,stat))
        walk(child,path)
walk(root)
for stat in m5.stats.stats_list:
    if stat.name.startswith(('board.processor.switch.core','board.cache_hierarchy')):
        infos.append((stat.name,stat))
rows=[];start=time.monotonic()
case=json.loads((out/'manifest.json').read_text())['case']
body_b=0;roi_started=False
def snapshot(cause,code):
    m5.stats.prepare();values={}
    for key,stat in infos:
        if isinstance(stat,native_stats.ScalarInfo):values[key]=stat.value if math.isfinite(stat.value) else None
        elif isinstance(stat,native_stats.VectorInfo):
            for i,val in enumerate(stat.result):
                sub=stat.subnames[i] if i<len(stat.subnames) and stat.subnames[i] else str(i)
                values[key+'::'+sub]=val if math.isfinite(val) else None
            values[key+'::total']=stat.total if math.isfinite(stat.total) else None
        elif isinstance(stat,native_stats.Vector2dInfo):
            for i,val in enumerate(stat.value):values[key+'::flat'+str(i)]=val if math.isfinite(val) else None
    rows.append(dict(cause=cause,code=code,tick=int(m5.curTick()),host_seconds=time.monotonic()-start,stats=values))
    with (out/'snapshots.jsonl').open('a') as stream:stream.write(json.dumps(rows[-1],separators=(',',':'))+'\n')
snapshot('start',0)
for attempt in range(20000):
    event=m5.simulate(50000000000);cause=event.getCause();code=event.getCode()
    snapshot(cause,code)
    if cause=='workbegin' and code==200 and not roi_started:
        m5.core.stage1Marker(1);roi_started=True
    if cause=='workend' and code==201:
        body_b+=1
        if body_b==case['total_units']//case['interval_units']:m5.core.stage1Marker(2)
    if cause=='m5_exit instruction encountered':break
    if cause not in ['workbegin','workend']:raise RuntimeError((cause,code))
else:raise RuntimeError('event limit')
m5.stats.dump()
print('STAGE2C_RUN_COMPLETE',len(rows),time.monotonic()-start,flush=True)
