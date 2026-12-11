"""Apply coordinated Stage 2B.2 changes to the existing observer worktree once."""
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[2]
S=Path.home()/'cache_predictor_isolation/simulator/gem5-stage2b'

def edit(rel,old,new,n=1):
    p=S/rel;t=p.read_text()
    assert t.count(old)==n,(rel,old,t.count(old))
    p.write_text(t.replace(old,new))

def main():
    shutil.copyfile(ROOT/'patches/stage2b/isolation_core.hh',S/'src/cpu/pred/isolation_core.hh')
    f='src/base/ownership_observer.hh'
    edit(f,'#include <string>','#include <string>\n#include <vector>')
    edit(f,'    bool enabled=false;','    bool enabled=false, detailed=false;\n    std::string prefix;\n    struct Registration { uint64_t domain,cr3,round,tick,user; };\n    std::vector<Registration> registrations;')
    edit(f,'        if (!p) return;\n        enabled=true; trace.open(std::string(p)+".tsv");',
         '        const char *a=std::getenv("OWNERSHIP_SUMMARY");\n        if (!p && !a) return;\n'
         '        enabled=true; detailed=p; prefix=p?p:a;\n        if (!detailed) return;\n        trace.open(prefix+".tsv");')
    edit(f,'        trace << event', '        if (!detailed) return;\n        trace << event')
    edit(f,'    void predict(uint64_t sn,uint64_t tid,uint64_t pc,ThreadContext *tc) {\n        if (!enabled) return;',
         '    Owner predict(uint64_t sn,uint64_t tid,uint64_t pc,ThreadContext *tc) {')
    edit(f,'        row("predict",tid,sn,pc,o,o);','        row("predict",tid,sn,pc,o,o);\n        return o;')
    edit(f,'        context=tc; Owner o=current(tc);',
         '        if (context && context!=tc) throw std::runtime_error("ownership supports one CPU/thread context only");\n        context=tc; Owner o=current(tc);')
    edit(f,'        if (!enabled) return;\n        auto i=pending.find({tid,sn});','        auto i=pending.find({tid,sn});')
    edit(f,'        if (!enabled || (workid!=100 && workid!=101)) return;','        if (workid!=100 && workid!=101) return;')
    edit(f,'        row("register",0,round,workid,o,o);','        row("register",0,round,workid,o,o);\n        registrations.push_back({d,o.cr3,round,curTick(),o.user});')
    edit(f,'        const char *p=std::getenv("OWNERSHIP_PREFIX");\n        std::ofstream out(std::string(p)+".counts.json");','        std::ofstream out(prefix+".counts.json");')
    edit(f,'        out << "\\n}\\n";', '''        out << ",\\n\\\"registrations\\\":[";
        bool first=true;
        for (const auto &r:registrations) {
            if (!first) out << ',';
            first=false;
            out << "{\\\"domain\\\":" << r.domain << ",\\\"cr3\\\":" << r.cr3
                << ",\\\"round\\\":" << r.round << ",\\\"tick\\\":" << r.tick
                << ",\\\"user\\\":" << r.user << '}';
        }
        out << "]\\n}\\n";''')
    edit('src/cpu/o3/bac.cc','            ownership::observer().predict(inst->seqNum, tid, fetch_pc.instAddr(), cpu->tcBase(tid));',
         '            bpu->setPredictionOwner(ownership::observer().predict(inst->seqNum, tid, fetch_pc.instAddr(), cpu->tcBase(tid)));')
    f='src/cpu/pred/conditional.hh'
    edit(f,'    virtual Prediction lookup(ThreadID tid, Addr pc, void *&bp_history) = 0;',
         '    virtual void setDomain(unsigned) {}\n    virtual bool requiresDomainOwnership() const { return false; }\n\n'
         '    virtual Prediction lookup(ThreadID tid, Addr pc, void *&bp_history) = 0;')
    f='src/cpu/pred/bpred_unit.hh'
    edit(f,'#define __CPU_PRED_BPRED_UNIT_HH__','#define __CPU_PRED_BPRED_UNIT_HH__\n#include "base/ownership_observer.hh"')
    edit(f,'    void dump();','    void dump();\n    ownership::Owner nextOwner;\n    bool ownerReady=false;\n    void setPredictionOwner(const ownership::Owner &o) { nextOwner=o; ownerReady=true; }')
    edit(f,'                         const StaticInstPtr &inst)\n            : seqNum(sn),',
         '                         const StaticInstPtr &inst, ownership::Owner o={})\n            : seqNum(sn), owner(o),')
    edit(f,'        InstSeqNum seqNum;','        InstSeqNum seqNum;\n        const ownership::Owner owner;')
    f='src/cpu/pred/bpred_unit.cc'
    edit(f,'    hist = new PredictorHistory(tid, seqNum, pc.instAddr(), inst);',
         '    if (cPred->requiresDomainOwnership() && !ownerReady)\n'
         '        throw std::runtime_error("isolation requires validated coupled frontend ownership");\n'
         '    hist = new PredictorHistory(tid, seqNum, pc.instAddr(), inst, nextOwner);\n'
         '    cPred->setDomain(hist->owner.domain);\n    ownerReady=false;')
def finish():
    edit('src/cpu/pred/BranchPredictor.py','    cxx_header = "cpu/pred/tournament.hh"',
         '    cxx_header = "cpu/pred/tournament.hh"\n'
         '    isolationMode = Param.String("P0", "P0/P0M/P1/P2/P3 conditional-direction policy")')
    f='src/cpu/pred/tournament.hh'
    edit(f,'#include <vector>','#include <vector>\n#include <memory>\n#include "cpu/pred/isolation_core.hh"')
    edit(f,'    TournamentBP(const TournamentBPParams &params);',
         '    TournamentBP(const TournamentBPParams &params);\n    ~TournamentBP();\n'
         '    void setDomain(unsigned d) override { domain=d; }\n'
         '    bool requiresDomainOwnership() const override { return isolation->mode!="P0"; }')
    edit(f,'  private:\n','  private:\n    std::unique_ptr<isolation::Core> isolation;\n    unsigned domain=0;\n',n=1)
    edit(f,'        unsigned globalHistory;','        unsigned owner=0;\n        unsigned globalHistory;')
    f='src/cpu/pred/tournament.cc'
    edit(f,'#include "cpu/pred/tournament.hh"','#include "cpu/pred/tournament.hh"\n#include "sim/sim_exit.hh"')
    edit(f,'    : ConditionalPredictor(params),','    : ConditionalPredictor(params),\n      isolation(new isolation::Core(params.isolationMode)),')
    edit(f,'    if (!isPowerOf2(localPredictorSize)) {',
         '    const char *summary=std::getenv("ISOLATION_PREFIX");\n    if (summary) {\n'
         '        const std::string prefix(summary);\n        registerExitCallback([this,prefix] { banked->dump(prefix); });\n    }\n'
         '    fatal_if(params.numThreads!=1 || instShiftAmt!=0 || params.localPredictorSize!=2048 ||\n'
         '             params.localHistoryTableSize!=2048 || params.globalPredictorSize!=8192 ||\n'
         '             params.choicePredictorSize!=8192 || localCtrBits!=2 || globalCtrBits!=2 || choiceCtrBits!=2,\n'
         '             "isolation experiment supports only pinned single-thread Tournament geometry");\n'
         '    if (!isPowerOf2(localPredictorSize)) {')
    edit(f,'inline\nunsigned\nTournamentBP::calcLocHistIdx',
         'TournamentBP::~TournamentBP()\n{\n    const char *p=std::getenv("ISOLATION_PREFIX");\n'
         '    if (p) isolation->dump(p);\n}\n\ninline\nunsigned\nTournamentBP::calcLocHistIdx')
    edit(f,'    bool local_prediction;',
         '    if (isolation->mode!="P0") {\n'
         '        auto *h=isolation->create(domain,pc,false); bp_history=h;\n'
         '        return predictWithDefaultLatency(isolation->prediction(*h));\n    }\n'
         '    isolation->legacy("predict",domain);\n    bool local_prediction;')
def lifecycle():
    f='src/cpu/pred/tournament.cc'
    edit(f,'\n    BPHistory *history = new BPHistory;','\n    BPHistory *history = new BPHistory;\n    history->owner=domain;',n=1)
    edit(f,'        BPHistory *history = new BPHistory;',
         '        BPHistory *history = new BPHistory;\n        history->owner=domain;\n        isolation->legacy("predict",domain);')
    edit(f,'    assert(uncond || bp_history);',
         '    if (isolation->mode!="P0") {\n'
         '        if (uncond) bp_history=isolation->create(domain,pc,true);\n'
         '        isolation->speculate(*static_cast<isolation::History *>(bp_history),taken); return;\n    }\n'
         '    assert(uncond || bp_history);')
    edit(f,'    // Update the global history for all branches',
         '    isolation->legacy("speculate",static_cast<BPHistory *>(bp_history)->owner);\n'
         '    // Update the global history for all branches')
    edit(f,'    assert(bp_history);',
         '    if (isolation->mode!="P0") {\n'
         '        auto *h=static_cast<isolation::History *>(bp_history);\n'
         '        if (squashed) isolation->correct(*h,taken); else isolation->commit(h,taken);\n'
         '        bp_history=h; return;\n    }\n    assert(bp_history);')
    edit(f,'    unsigned local_history_idx = calcLocHistIdx(pc);',
         '    isolation->legacy(squashed?"recover":"commit",history->owner);\n'
         '    unsigned local_history_idx = calcLocHistIdx(pc);')
    edit(f,'TournamentBP::squash(ThreadID tid, void * &bp_history)\n{',
         'TournamentBP::squash(ThreadID tid, void * &bp_history)\n{\n'
         '    if (isolation->mode!="P0") {\n        auto *h=static_cast<isolation::History *>(bp_history);\n'
         '        isolation->squash(h); bp_history=h; return;\n    }')
    edit(f,'    // Restore global history to state prior to this branch.',
         '    isolation->legacy("squash",history->owner);\n    // Restore global history to state prior to this branch.')
    for rel in ['src/cpu/pred/tournament.hh','src/cpu/pred/tournament.cc']:
        p=S/rel
        p.write_text(p.read_text().replace('isolation->','banked->').replace('> isolation;','> banked;').replace('isolation(new isolation','banked(new isolation'))
    print('Coordinated functional ownership and banked Tournament changes applied.')

if __name__=='__main__':
    import sys
    if '--lifecycle-only' not in sys.argv:
        if '--tournament-only' not in sys.argv:main()
        finish()
    lifecycle()
