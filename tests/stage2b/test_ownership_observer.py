"""Compile the production observer against minimal ThreadContext test doubles."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import argparse

ROOT=Path(__file__).resolve().parents[2]

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--functional-header');parser.add_argument('--logging-disabled',action='store_true');args=parser.parse_args()
    start=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='ownership-component-') as name:
        d=Path(name)
        files={
          'arch/x86/isa.hh':'#pragma once\n#include <cstdint>\nnamespace gem5 { struct TestISA { bool user=true; bool inUserMode(){return user;} }; }\n',
          'arch/x86/regs/misc.hh':'#pragma once\nnamespace gem5 { namespace X86ISA { namespace misc_reg { enum {Cr3}; } } }\n',
          'cpu/thread_context.hh':'#pragma once\n#include "arch/x86/isa.hh"\nnamespace gem5 { struct ThreadContext { TestISA isa; uint64_t cr3=4096; TestISA* getIsaPtr(){return &isa;} uint64_t readMiscRegNoEffect(int){return cr3;} }; }\n',
          'sim/cur_tick.hh':'#pragma once\nnamespace gem5 { inline unsigned long long curTick(){return 7;} }\n',
        }
        for p,s in files.items():
            target=d/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(s)
        cpp=d/'test.cc'
        cpp.write_text('''#include <cassert>
#include "ownership_observer.hh"
int main() {
 using namespace gem5; using namespace gem5::ownership;
 ThreadContext tc; Observer o;
 o.predict(1,0,0x400000,&tc); assert(o.pending.at({0,1}).domain==0);
 o.registration(&tc,100,0); assert(o.registered.at(4096)==1);
 assert(o.pending.at({0,1}).domain==0); // no retroactive relabeling
 o.predict(2,0,0x400000,&tc); assert(o.pending.at({0,2}).domain==1);
 tc.cr3=8192; o.registration(&tc,101,0);
 o.predict(3,0,0x400000,&tc); assert(o.pending.at({0,3}).domain==2);
 o.event("spec_update",2,0,0x400000);
 o.event("resolve",2,0,0x400000);
 o.event("recover",2,0,0x400000);
 assert(o.pending.at({0,2}).domain==1);
 assert(o.counts.at("original_differs_current/recover")==1);
 o.event("squash",2,0,0x400000,true); assert(!o.pending.count({0,2}));
 tc.isa.user=false;
 o.predict(4,0,0xffffffff81000000ULL,&tc); assert(o.pending.at({0,4}).domain==3);
 o.predict(5,0,0x400000,&tc); assert(o.pending.at({0,5}).domain==0);
 o.registration(&tc,100,1); assert(o.counts.at("registration_conflict")==1);
 tc.isa.user=true; tc.cr3=8192; o.registration(&tc,100,1);
 assert(o.registered.at(8192)==2); assert(o.counts.at("registration_conflict")==2);
 tc.cr3=12288; o.registration(&tc,100,1);
 assert(!o.registered.count(12288)); assert(o.counts.at("registration_conflict")==3);
 tc.cr3=4096; o.predict(6,0,0x400000,&tc); assert(o.pending.at({0,6}).domain==1);
 o.event("commit",3,0,0x400000,true);
 assert(o.counts.at("original_differs_current/commit")==1);
 o.event("commit",1,0,0x400000,true);
 o.event("squash",4,0,0,true); o.event("squash",5,0,0,true);
 o.event("commit",6,0,0,true); assert(o.pending.empty());
}
''')
        if args.functional_header:
            import shutil
            shutil.copyfile(args.functional_header,d/'ownership_observer.hh')
        command=['g++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(d),
                 '-I'+str(ROOT/'patches/stage2b'),str(cpp),'-o',str(d/'test')]
        subprocess.run(command,check=True)
        env=os.environ.copy();env['OWNERSHIP_PREFIX']=str(d/'component')
        if args.logging_disabled:
            env.pop('OWNERSHIP_PREFIX',None);env.pop('OWNERSHIP_SUMMARY',None)
        subprocess.run([str(d/'test')],env=env,check=True)
        result=dict(status='PASS',logging_disabled=args.logging_disabled,scope='production observer logic with ThreadContext doubles; not gem5 privilege integration',
                    cases=['unknown before registration','no retroactive relabeling','two CR3 bindings',
                           'immutable owner through spec_update/resolve/recover/squash/commit',
                           'kernel classification','PC/CPL ambiguity','conflicting registration rejected',
                           'private identity retained across switching','pending lifecycle closes'],
                    command=command,host_seconds=time.monotonic()-start)
        print(json.dumps(result,indent=2))

if __name__=='__main__':main()
