// Stage 2B.1 observer only: no events, predictor or guest state modified.
#ifndef GEM5_OWNERSHIP_OBSERVER_HH
#define GEM5_OWNERSHIP_OBSERVER_HH
#include <cstdlib>
#include <fstream>
#include <map>
#include <string>
#include <vector>
#include <stdexcept>
#include "arch/x86/isa.hh"
#include "arch/x86/regs/misc.hh"
#include "cpu/thread_context.hh"
#include "sim/cur_tick.hh"

namespace gem5 { namespace ownership {
// 0 unknown; 1 A; 2 B; 3 kernel. CR3 is an address-space key, not PID.
struct Owner { uint64_t domain=0, user=0, cr3=0; };
class Observer {
  public:
    bool enabled=false, detailed=false;
    std::string prefix;
    struct Registration { uint64_t domain,cr3,round,tick,user; };
    std::vector<Registration> registrations;
    std::ofstream trace;
    std::map<uint64_t,uint64_t> registered;
    std::map<std::pair<uint64_t,uint64_t>,Owner> pending;
    std::map<std::string,uint64_t> counts;
    ThreadContext *context=nullptr;
    Owner last;
    bool haveLast=false;
    Observer() {
        const char *p=std::getenv("OWNERSHIP_PREFIX");
        const char *a=std::getenv("OWNERSHIP_SUMMARY");
        if (!p && !a) return;
        enabled=true; detailed=p; prefix=p?p:a;
        if (!detailed) return;
        trace.open(prefix+".tsv");
        if (!trace) throw std::runtime_error("ownership trace open failed");
        trace << "event\ttick\ttid\tseq\tpc\tdomain\tuser\tcr3\tcurrent_domain\tcurrent_user\tcurrent_cr3\n";
    }
    Owner current(ThreadContext *tc) {
        Owner o;
        o.user=tc->getIsaPtr()->inUserMode();
        o.cr3=tc->readMiscRegNoEffect(X86ISA::misc_reg::Cr3);
        auto i=registered.find(o.cr3);
        o.domain=o.user ? (i==registered.end()?0:i->second) : 3;
        return o;
    }
    void row(const char *event,uint64_t tid,uint64_t sn,uint64_t pc,
             const Owner &o,const Owner &now) {
        ++counts[std::string(event)+"/"+std::to_string(o.domain)];
        if (!detailed) return;
        trace << event << '\t' << curTick() << '\t' << tid << '\t' << sn
              << '\t' << pc << '\t' << o.domain << '\t' << o.user << '\t'
              << o.cr3 << '\t' << now.domain << '\t' << now.user << '\t'
              << now.cr3 << '\n';
    }
    Owner predict(uint64_t sn,uint64_t tid,uint64_t pc,ThreadContext *tc) {
        if (context && context!=tc) throw std::runtime_error("ownership supports one CPU/thread context only");
        context=tc; Owner o=current(tc);
        // In this pinned low-user/high-kernel mapping, disagreement signals
        // ambiguity. Never turn a predicted high PC into a kernel owner.
        if (bool(pc>>63)==bool(o.user)) { o.domain=0; ++counts["pc_privilege_ambiguous"]; }
        if (haveLast && (o.domain!=last.domain || o.user!=last.user || o.cr3!=last.cr3)) {
            row("transition",tid,sn,pc,last,o);
            counts["outstanding_at_transition"]+=pending.size();
        }
        last=o; haveLast=true;
        if (!pending.emplace(std::make_pair(tid,sn),o).second)
            throw std::runtime_error("duplicate ownership prediction");
        row("predict",tid,sn,pc,o,o);
        return o;
    }
    void event(const char *name,uint64_t sn,uint64_t tid,uint64_t pc,bool terminal=false) {
        auto i=pending.find({tid,sn});
        if (i==pending.end()) { ++counts[std::string("missing/")+name]; return; }
        Owner now=context?current(context):Owner{};
        if (i->second.domain!=now.domain || i->second.user!=now.user || i->second.cr3!=now.cr3)
            ++counts[std::string("original_differs_current/")+name];
        row(name,tid,sn,pc,i->second,now);
        if (terminal) pending.erase(i);
    }
    void registration(ThreadContext *tc,uint64_t workid,uint64_t round) {
        if (workid!=100 && workid!=101) return;
        Owner o=current(tc); uint64_t d=workid-99;
        if (!o.user || (registered.count(o.cr3) && registered[o.cr3]!=d)) {
            ++counts["registration_conflict"]; row("registration_rejected",0,round,workid,o,o); return;
        }
        // Also refuse two distinct CR3 values claiming the same protected ID.
        for (const auto &entry:registered)
            if (entry.second==d && entry.first!=o.cr3) {
                ++counts["registration_conflict"]; row("registration_rejected",0,round,workid,o,o); return;
            }
        registered[o.cr3]=d; o.domain=d;
        row("register",0,round,workid,o,o);
        registrations.push_back({d,o.cr3,round,curTick(),o.user});
    }
    ~Observer() {
        if (!enabled) return;
        std::ofstream out(prefix+".counts.json");
        out << "{\n\"pending_at_shutdown\":" << pending.size();
        for (const auto &c:counts) out << ",\n\"" << c.first << "\":" << c.second;
        out << ",\n\"registrations\":[";
        bool first=true;
        for (const auto &r:registrations) {
            if (!first) out << ',';
            first=false;
            out << "{\"domain\":" << r.domain << ",\"cr3\":" << r.cr3
                << ",\"round\":" << r.round << ",\"tick\":" << r.tick
                << ",\"user\":" << r.user << '}';
        }
        out << "]\n}\n";
    }
};
inline Observer &observer() { static Observer o; return o; }
} }
#endif
