// Stage 1 observational instrumentation. No simulated events are scheduled.
#ifndef GEM5_STAGE1_TRACE_HH
#define GEM5_STAGE1_TRACE_HH
#include <cstdlib>
#include <fstream>
#include <map>
#include <memory>
#include <set>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
#include "mem/request.hh"
#include "sim/cur_tick.hh"

namespace gem5 { namespace stage1 {
using Fields = std::initializer_list<std::pair<const char*, uint64_t>>;
struct RequestState {
    uint64_t id=0, parent=0;
};
struct Extension : public gem5::Extension<Request, Extension> {
    RequestState state;
    std::unique_ptr<ExtensionBase> clone() const override;
};
struct Branch { bool resolved=false; bool bad=false; };
struct Fetch {
    uint64_t fetched=0, retired=0, discarded=0, ambiguous=0;
};
class Recorder {
  public:
    bool enabled=false, detailed=false;
    uint64_t serial=0, nextRequest=0;
    std::string prefix;
    std::ofstream trace;
    std::map<std::string,uint64_t> counts, tracking;
    std::map<std::pair<uint64_t,uint64_t>,Branch> active;
    std::map<uint64_t,Fetch> fetches;
    std::map<uint64_t,uint64_t> current;
    std::map<uint64_t,std::map<uint64_t,uint64_t>> buffers;
    std::map<std::pair<uint64_t,uint64_t>,std::vector<uint64_t>> instructions;
    Recorder() {
        const char* mode=std::getenv("STAGE1_MODE");
        enabled=mode && std::string(mode)!="off";
        detailed=enabled && std::string(mode)=="trace";
        if (!enabled) return;
        const char* path=std::getenv("STAGE1_PREFIX");
        if (!path) throw std::runtime_error("STAGE1_PREFIX required");
        prefix=path;
        if (detailed) {
            trace.open(prefix+".jsonl",std::ios::out|std::ios::trunc);
            if (!trace) throw std::runtime_error("Cannot open Stage 1 trace");
        }
    }
    void event(const char* kind,const std::string& actor,Fields fields={}) {
        if (!enabled) return;
        ++counts[actor+"/"+kind];
        ++serial;
        if (!detailed) return;
        trace << "{\"event\":\"" << kind << "\",\"actor\":\"" << actor
              << "\",\"event_id\":" << serial << ",\"tick\":" << curTick();
        for (const auto& f:fields) trace << ",\"" << f.first << "\":" << f.second;
        trace << "}\n";
    }
    uint64_t id(const RequestPtr& req) {
        if (!enabled || !detailed) return 0;
        auto ext=req->getExtension<Extension>();
        if (!ext) {
            ext=std::make_shared<Extension>();
            ext->state.id=++nextRequest;
            req->setExtension(ext);
            event("request_create","request",{{"rid",ext->state.id}});
        }
        return ext->state.id;
    }
    void predict(uint64_t sn,uint64_t tid,uint64_t pc,bool taken,
                 uint64_t target,bool conditional,bool direction,bool btb) {
        if (!enabled) return;
        if (!detailed) { event("branch_predict","cpu"); return; }
        active[{tid,sn}]={false,false};
        uint64_t unresolved=0;
        for (auto& b:active) if (b.first.first==tid && !b.second.resolved) ++unresolved;
        event("branch_predict","cpu",{{"seq",sn},{"tid",tid},{"pc",pc},
              {"taken",taken},{"target",target},{"conditional",conditional},
              {"direction",direction},{"btb_hit",btb},{"unresolved",unresolved}});
    }
    void resolve(uint64_t sn,uint64_t tid,uint64_t pc,bool taken,
                 uint64_t target,bool bad,uint64_t context) {
        if (!enabled) return;
        event("branch_resolve","cpu",{{"seq",sn},{"tid",tid},{"context",context},
              {"pc",pc},{"taken",taken},{"target",target},{"bad",bad}});
        if (!detailed) return;
        auto it=active.find({tid,sn});
        if (it!=active.end()) {
            it->second={true,bad};
            if (!bad) active.erase(it);
        }
    }
    void close(uint64_t sn,uint64_t tid,const char* kind,Fields extra={}) {
        if (!enabled) return;
        event(kind,"cpu",{{"seq",sn},{"tid",tid}});
        active.erase({tid,sn});
    }
    void issue(const RequestPtr& req,uint64_t tid,uint64_t pc) {
        if (!enabled) return;
        auto rid=id(req);
        event("fetch_issue","cpu",{{"rid",rid},{"tid",tid},{"context",uint64_t(req->contextId())},
              {"vaddr",req->getVaddr()},{"pc",pc},{"bytes",req->getSize()}});
        if (!detailed) return;
        fetches[rid];
        for (const auto& b:active) if (b.first.first==tid)
            event("fetch_ancestor","cpu",{{"rid",rid},{"tid",tid},{"seq",b.first.second},
                  {"already_resolved",b.second.resolved},{"already_bad",b.second.bad}});
    }
    void response(const RequestPtr& req,uint64_t tid,bool accepted) {
        if (!enabled) return;
        auto rid=id(req);
        event("fetch_complete","cpu",{{"rid",rid},{"tid",tid},{"accepted",accepted}});
        if (!detailed) return;
        if (accepted) {
            current[tid]=rid;
            buffers[tid][req->getVaddr() & ~uint64_t(63)]=rid;
        }
    }
    void instruction(uint64_t sn,uint64_t tid,uint64_t pc,uint64_t bytes) {
        if (!enabled || !detailed) return;
        auto first=pc & ~uint64_t(63);
        auto last=(pc+(bytes ? bytes-1 : 0)) & ~uint64_t(63);
        std::set<uint64_t> origins;
        bool incomplete=(bytes==0);
        for (auto line : {first,last}) {
            auto it=buffers[tid].find(line);
            if (it==buffers[tid].end() || !fetches.count(it->second)) incomplete=true;
            else origins.insert(it->second);
        }
        for (auto rid:origins) {
            instructions[{tid,sn}].push_back(rid);
            ++fetches[rid].fetched;
            fetches[rid].ambiguous+=incomplete;
            ++tracking["mapped_fetched_associations"];
        }
        if (incomplete) ++tracking["incompletely_mapped_fetched_uops"];
    }
    void retire(uint64_t sn,uint64_t tid,uint64_t pc,bool macro) {
        if (!enabled) return;
        auto it=instructions.find({tid,sn});
        if (it!=instructions.end()) {
            for (auto rid:it->second) {
                ++fetches[rid].retired;
                ++tracking["mapped_retired_associations"];
            }
            instructions.erase(it);
        } else ++tracking["unmapped_retired_uops"];
        // Record architectural committed instruction footprint once per line.
        if (macro && committedLines.insert(pc & ~uint64_t(63)).second)
            event("committed_code_line","cpu",{{"vaddr",pc & ~uint64_t(63)}});
    }
    std::set<uint64_t> committedLines;
    void squash(uint64_t sn,uint64_t tid,uint64_t source) {
        if (!enabled) return;
        event("fetch_squash","cpu",{{"seq",sn},{"tid",tid},{"source",source}});
        if (!detailed) return;
        current[tid]=0;
        auto it=instructions.upper_bound({tid,sn});
        while (it!=instructions.end() && it->first.first==tid) {
            for (auto rid:it->second) {
                ++fetches[rid].discarded;
                ++tracking["mapped_discarded_associations"];
            }
            it=instructions.erase(it);
        }
    }
    ~Recorder() {
        if (!enabled) return;
        for (const auto& item:fetches) {
            const auto& f=item.second;
            event("fetch_final","cpu",{{"rid",item.first},{"fetched",f.fetched},
                  {"retired",f.retired},{"discarded",f.discarded},
                  {"pending",f.fetched-f.retired-f.discarded},{"ambiguous",f.ambiguous}});
        }
        std::ofstream file(prefix+".counts.json");
        file << "{\"events\":" << serial << ",\"detailed\":" << detailed << ",\"counts\":{";
        bool first=true;
        for (const auto& c:counts) { if (!first) file << ','; first=false;
            file << '\"' << c.first << "\":" << c.second; }
        file << "},\"tracking\":{"; first=true;
        for (const auto& c:tracking) { if (!first) file << ','; first=false;
            file << '\"' << c.first << "\":" << c.second; }
        file << "}}\n";
    }
};
inline Recorder& recorder() { static Recorder instance; return instance; }
inline bool on() { return recorder().enabled; }
inline std::unique_ptr<ExtensionBase> Extension::clone() const {
    auto ext=std::make_unique<Extension>();
    ext->state.id=++recorder().nextRequest;
    ext->state.parent=state.id;
    recorder().event("request_clone","request",{{"rid",ext->state.id},{"parent",state.id}});
    return ext;
}
inline void cache(const char* kind,const std::string& actor,const RequestPtr& req,
                  uint64_t line,Fields extra={}) {
    if (!on()) return;
    auto& r=recorder();
    auto rid=r.id(req);
    // Extra operation fields are separate ordered records to keep the schema fixed.
    r.event(kind,actor,{{"rid",rid},{"line",line},{"instruction",req->isInstFetch()}});
}
}} // namespace gem5::stage1
#endif
