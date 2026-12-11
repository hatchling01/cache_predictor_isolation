from pathlib import Path
import shutil
root=Path(__file__).resolve().parents[2]
src=Path.home()/"cache_predictor_isolation/simulator/gem5-stage1"
shutil.copyfile(root/"patches/stage1/stage1_trace.hh",src/"src/base/stage1_trace.hh")
p=src/"src/cpu/o3/fetch.cc"
text=p.read_text()
old='stage1::recorder().instruction(seq, tid);'
assert text.count(old)==1
text=text.replace(old,'stage1::recorder().instruction(seq, tid, this_pc.instAddr(),\n        curMacroop ? curMacroop->size() : staticInst->size());')
p.write_text(text)
