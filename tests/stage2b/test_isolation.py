"""Production C++ core vs sparse reference equations and adversarial invariants."""
import hashlib
import itertools
import json
import os
from pathlib import Path
import random
import resource
import subprocess
import tempfile
import time

ROOT=Path(__file__).resolve().parents[2]
MODES=['P0','P0M','P1','P2','P3']

class Driver:
    def __init__(self,exe,mode):
        env=os.environ.copy();env.pop('OWNERSHIP_PREFIX',None);env.pop('OWNERSHIP_SUMMARY',None)
        self.p=subprocess.Popen([str(exe),mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,env=env)
        self.next=0
    def ask(self,s):
        self.p.stdin.write(s+'\n');self.p.stdin.flush()
        return tuple(map(int,self.p.stdout.readline().split()))
    def new(self,d,pc=0,u=False):
        self.next+=1;return self.next,self.ask(f'n {self.next} {d} {pc} {int(u)}')
    def one(self,d,taken,pc=0,u=False):
        i,p=self.new(d,pc,u);self.ask(f's {i} {p[0]}')
        if p[0]!=taken:self.ask(f'r {i} {int(taken)}')
        self.ask(f'c {i} {int(taken)}');return p
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0

class Reference:
    # Sparse mathematical state: absence means zero; tables need not be copied
    # from C++ or represented as vectors. Logical history is explicitly bounded.
    def __init__(self,half=False):
        self.l=1024 if half else 2048;self.g=4096 if half else 8192
        self.local={};self.history={};self.global_={};self.choice={};self.gh=0
    def before(self,pc,u):
        idx=pc%self.l;lh=self.history.get(idx,0)%self.l;gh=self.gh
        lp=self.local.get(lh,0)>=2;gp=self.global_.get(gh,0)>=2
        pred=True if u else (gp if self.choice.get(gh,0)>=2 else lp)
        return (idx,lh,gh,lp,gp,u),int(pred)
    def spec(self,h,t):
        idx,lh,gh,lp,gp,u=h;self.gh=(2*self.gh+t)%self.g
        if not u:self.history[idx]=(2*self.history.get(idx,0)+t)%self.l
    def recover(self,h,t):
        idx,lh,gh,lp,gp,u=h;self.gh=(2*gh+t)%self.g
        if not u:self.history[idx]=(2*lh+t)%self.l
    def commit(self,h,t):
        idx,lh,gh,lp,gp,u=h
        def adjust(table,i,up):table[i]=min(3,max(0,table.get(i,0)+(1 if up else -1)))
        if not u and lp!=gp:adjust(self.choice,gh,gp==t)
        adjust(self.global_,gh,t)
        if not u:adjust(self.local,lh,t)
    def hash(self):
        h=1469598103934665603
        for table,n in [(self.local,self.l),(self.history,self.l),(self.global_,self.g),(self.choice,self.g)]:
            for i in range(n):h=((h^table.get(i,0))*1099511628211)&((1<<64)-1)
        return ((h^self.gh)*1099511628211)&((1<<64)-1)

def main():
    start=time.monotonic();results=[];assertions=0
    with tempfile.TemporaryDirectory(prefix='isolation-test-') as tmp:
        exe=Path(tmp)/'driver'
        command=['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror','-I'+str(ROOT/'patches/stage2b'),str(ROOT/'tests/stage2b/isolation_driver.cc'),'-o',str(exe)]
        subprocess.run(command,check=True)
        # Independent reference on long serial event sequences, including
        # address collisions, opposing outcomes, unconditional histories and
        # recovery. Compare every decision and periodic complete logical hashes.
        for mode in MODES:
            d=Driver(exe,mode);refs={};last=0;rng=random.Random(822)
            def bank(o):return 0 if mode=='P0' else ((1 if o==3 else (2 if o==0 else 0)) if mode in ['P0M','P1'] else ({1:0,2:1,3:2,0:3}[o]))
            for j in range(640):
                o=rng.randrange(4);b=bank(o)
                if mode=='P1' and o in [1,2] and o!=last:
                    if last:refs[b]=Reference()
                    last=o
                ref=refs.setdefault(b,Reference(mode=='P2' and o in [1,2]))
                pc=rng.choice([0,1,1023,1024,2047,2048,4095,8192]);u=j%9==0;t=int((j%7)<4) if o!=2 else j%2
                h,p=ref.before(pc,u);i,actual=d.new(o,pc,u);assert actual[:3]==(p,o,b);assertions+=1
                d.ask(f's {i} {p}');ref.spec(h,p)
                if p!=t:d.ask(f'r {i} {t}');ref.recover(h,t)
                d.ask(f'c {i} {t}');ref.commit(h,t)
                if j%23==0:assert d.ask(f'h {b}')[0]==ref.hash();assertions+=1
            for b,ref in refs.items():assert d.ask(f'h {b}')[0]==ref.hash();assertions+=1
            d.close();results.append(dict(test='sparse_reference_decisions_and_state',mode=mode,events=640,status='PASS'))
        # Saturation and direct boundary assertions, independent of hash oracle.
        d=Driver(exe,'P3')
        for _ in range(8):d.one(1,True,0,True)
        assert d.ask('v 0 g 0')==(1,);assert d.ask('v 0 g 127')==(1,)
        for _ in range(28):d.one(1,True)
        assert d.ask('v 0 g 8191')==(3,);assert d.ask('v 0 l 2047')==(3,)
        for _ in range(28):d.one(1,False)
        assert d.ask('v 0 g 0')==(0,);assert d.ask('v 0 l 0')==(0,)
        i,p=d.new(1,1023);assert p[2]==0;d.ask(f's {i} {p[0]}');d.ask(f'x {i}')
        assert d.ask('b')[1]==0;d.close();assertions+=8
        d=Driver(exe,'P2');assert d.ask('g 0')==(1024,1024,4096,4096,28684)
        assert d.ask('g 1')==d.ask('g 0');assert d.ask('g 2')==(2048,2048,8192,8192,59405)
        d.one(1,True,1023);assert d.ask('v 0 h 1023')==(1,)
        d.one(1,True,1024);assert d.ask('v 0 h 0')==(1,)
        assert d.ask('v 1 h 0')==(0,);d.close();assertions+=6
        # Independent A event stream, changing B activity. Hashes include every
        # logical private table/history entry, not only the current index.
        for mode in ['P2','P3']:
            paths=[]
            for activity in [0,1,7]:
                d=Driver(exe,mode);trajectory=[]
                for j in range(48):
                    for k in range(activity):d.one(2,not bool(j%2),pc=2048*(k+1))
                    p=d.one(1,bool(j%3),pc=2048*(j%4));trajectory.append((p[0],d.ask('h 0')[0]))
                paths.append(trajectory);d.close()
            assert paths[0]==paths[1]==paths[2];assertions+=2
            results.append(dict(test='fixed_A_vary_B_decisions_and_full_state',mode=mode,activity=[0,1,7],status='PASS'))
        # Reverse-order nested squash restores the original logical state;
        # interleaved kernel/unknown banks must not change user snapshots.
        for mode in ['P0M','P1','P2','P3']:
            d=Driver(exe,mode);d.one(1,True);before=d.ask('h 0')[0];hs=[]
            for pc in [0,2048,1,2049]:
                i,p=d.new(1,pc);d.ask(f's {i} {p[0]}');hs.append(i)
            for _ in range(5):d.one(3,True);d.one(0,False)
            for i in reversed(hs):d.ask(f'x {i}')
            assert d.ask('h 0')[0]==before;assert d.ask('b')[1]==0;assertions+=2
            d.close();results.append(dict(test='nested_squash_kernel_unknown_separation',mode=mode,status='PASS'))
        # P1: complete reset, initial activation, K/U do not reset; stale
        # speculative updates, recovery, squash and commit cannot change state.
        d=Driver(exe,'P1');d.one(1,True);pristine=Driver(exe,'P1');zero=pristine.ask('h 0')[0];pristine.close()
        for j in range(80):d.one(1,True,j)
        histories=[d.new(1,j)[0] for j in range(4)]
        d.one(3,True);d.one(0,True);assert d.ask('t resets')==(0,)
        i,p=d.new(2,0);assert p[0]==0;assert d.ask('h 0')[0]==zero
        d.ask(f's {histories[0]} 1');d.ask(f'r {histories[1]} 1');d.ask(f'x {histories[2]}');d.ask(f'c {histories[3]} 1')
        assert d.ask('h 0')[0]==zero
        d.ask(f'c {histories[0]} 1');d.ask(f'x {histories[1]}');d.ask(f'x {i}')
        for phase in ['speculate','recover','commit','squash']:assert d.ask('t stale/'+phase)[0]>0;assertions+=1
        assert d.ask('t resets')==(1,);assert d.ask('t initial_activation')==(1,);assert d.ask('b')[1]==0
        d.close();assertions+=6;results.append(dict(test='P1_all_reset_state_and_all_stale_paths',status='PASS'))
        # Shared-user control must actually allow interference.
        paths=[];decisions=[]
        for activity in [0,40]:
            d=Driver(exe,'P0M')
            for j in range(activity):d.one(2,True,0)
            paths.append(d.ask('h 0')[0]);i,p=d.new(1);decisions.append(p[0]);d.ask(f'x {i}');d.close()
        assert paths[0]!=paths[1];assert decisions==[0,1];assertions+=2
        # Saved original owner/bank through direct A->B transitions, including
        # a recovery and commit after B has become current; lifetime closes.
        for mode in ['P2','P3']:
            d=Driver(exe,mode);i,p=d.new(1);d.ask(f's {i} {p[0]}');d.one(2,True)
            b=d.ask('h 1')[0];d.ask(f'r {i} 1');d.ask(f'c {i} 1');assert d.ask('h 1')[0]==b;assert d.ask('b')[1]==0
            assert d.ask('v 0 l 0')==(1,);d.close();assertions+=3
        result=dict(status='PASS',assertions=assertions,reference_events=3200,results=results,
                    additional_checks=['saturation','P0M_user_interference','P2_index_boundaries','original_bank_after_switch','all_histories_released','logging_environment_absent'],
                    production_header_sha256=hashlib.sha256((ROOT/'patches/stage2b/isolation_core.hh').read_bytes()).hexdigest(),
                    command=command,host_seconds=time.monotonic()-start,
                    self_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    children_peak_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
        out=ROOT/'results/processed/stage2b/isolation';out.mkdir(exist_ok=True,parents=True)
        (out/'component.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':main()
