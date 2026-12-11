from pathlib import Path
import shutil
root=Path(__file__).resolve().parents[2]
src=Path.home()/"cache_predictor_isolation/simulator/gem5-stage1"
shutil.copyfile(root/'patches/stage1/stage1_trace.hh',src/'src/base/stage1_trace.hh')
p=src/'src/cpu/o3/fetch.cc'
text=p.read_text().replace('#include "base/stage1_trace.hh"','#include "base/stage1_trace.hh"\n#include "arch/x86/pcstate.hh"')
old='curMacroop ? curMacroop->size() : staticInst->size()'
assert text.count(old)==1
p.write_text(text.replace(old,'this_pc.as<X86ISA::PCState>().size()'))
