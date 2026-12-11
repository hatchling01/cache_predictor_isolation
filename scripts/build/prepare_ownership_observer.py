"""Create isolated observer worktree; reuse a COPY of existing build products."""
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[2]
NATIVE=Path.home()/'cache_predictor_isolation/simulator'
BASE=NATIVE/'gem5-stage1'
DEST=NATIVE/'gem5-stage2b'

def main():
    if DEST.exists():
        raise RuntimeError('Refusing to overwrite existing observer worktree')
    subprocess.run(['git','-C',str(BASE),'worktree','add','-b','stage2b-ownership',str(DEST),
                    '6beab15986c8198fadbc4c7fb0eb1d6ba6b72242'],check=True)
    # Never hard-link: SCons must not overwrite validated build products.
    subprocess.run(['cp','--reflink=auto','-a',str(BASE/'build'),str(DEST/'build')],check=True)
    shutil.copyfile(ROOT/'patches/stage2b/ownership_observer.hh',DEST/'src/base/ownership_observer.hh')
    def edit(rel,old,new):
        p=DEST/rel;s=p.read_text()
        if s.count(old)!=1:raise RuntimeError((rel,old,s.count(old)))
        p.write_text(s.replace(old,new))
    files=['src/cpu/o3/bac.cc','src/cpu/o3/iew.cc','src/cpu/pred/bpred_unit.cc','src/sim/pseudo_inst.cc']
    for rel in files:
        p=DEST/rel;p.write_text('#include "base/ownership_observer.hh"\n'+p.read_text())
    edit(files[0], '            Prediction pred =\n                bpu->predict(inst->staticInst, inst->seqNum, fetch_pc, tid);',
         '            ownership::observer().predict(inst->seqNum, tid, fetch_pc.instAddr(), cpu->tcBase(tid));\n'
         '            Prediction pred =\n                bpu->predict(inst->staticInst, inst->seqNum, fetch_pc, tid);')
    edit(files[1], '        updateExeInstStats(inst);',
         '        if (inst->isControl() && inst->isExecuted() && inst->getFault() == NoFault)\n'
         '            ownership::observer().event("resolve", inst->seqNum, inst->threadNumber, inst->pcState().instAddr());\n'
         '        updateExeInstStats(inst);')
    edit(files[2], '    cPred->updateHistories(tid, hist->pc, hist->uncond, hist->predTaken,',
         '    ownership::observer().event("spec_update", hist->seqNum, tid, hist->pc);\n'
         '    cPred->updateHistories(tid, hist->pc, hist->uncond, hist->predTaken,')
    edit(files[2], '    cPred->update(tid, hist->pc, hist->actuallyTaken, hist->bpHistory, false,',
         '    ownership::observer().event("commit", hist->seqNum, tid, hist->pc, true);\n'
         '    cPred->update(tid, hist->pc, hist->actuallyTaken, hist->bpHistory, false,')
    edit(files[2], '    cPred->squash(tid, history->bpHistory);',
         '    ownership::observer().event("squash", history->seqNum, tid, history->pc, true);\n'
         '    cPred->squash(tid, history->bpHistory);')
    edit(files[2], '        cPred->update(tid, hist->pc, actually_taken, hist->bpHistory, true,',
         '        ownership::observer().event("recover", hist->seqNum, tid, hist->pc);\n'
         '        cPred->update(tid, hist->pc, actually_taken, hist->bpHistory, true,')
    edit(files[3], '    DPRINTF(PseudoInst, "pseudo_inst::workbegin(%i, %i)\\n", workid, threadid);',
         '    ownership::observer().registration(tc, workid, threadid);\n'
         '    DPRINTF(PseudoInst, "pseudo_inst::workbegin(%i, %i)\\n", workid, threadid);')
    print(DEST)

if __name__=='__main__':main()
