// Production conditional-direction banking logic; no gem5 events or caches.
#ifndef GEM5_ISOLATION_CORE_HH
#define GEM5_ISOLATION_CORE_HH
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <limits>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>
namespace gem5 { namespace isolation {
struct Bank {
    unsigned nl, nh, ng, nc;
    std::vector<uint8_t> local, global, choice;
    std::vector<uint32_t> history;
    uint32_t ghr=0;
    uint64_t generation=0;
    uint64_t writes=0; // Audit bookkeeping, not modeled predictor storage.
    Bank(unsigned l=2048,unsigned h=2048,unsigned g=8192,unsigned c=8192)
      : nl(l),nh(h),ng(g),nc(c),local(l),global(g),choice(c),history(h) {}
    uint32_t mask() const { return std::max(ng,nc)-1; }
    void reset() {
        if (generation==std::numeric_limits<uint64_t>::max())
            throw std::runtime_error("isolation generation exhausted");
        ++generation;
        std::fill(local.begin(),local.end(),0); std::fill(global.begin(),global.end(),0);
        std::fill(choice.begin(),choice.end(),0); std::fill(history.begin(),history.end(),0); ghr=0;
    }
    uint64_t hash() const { // Logical history bits, not unused host upper bits.
        uint64_t h=1469598103934665603ULL;
        auto add=[&](uint64_t v) { h^=v; h*=1099511628211ULL; };
        for(auto v:local)add(v);
        for(auto v:history)add(v&(nl-1));
        for(auto v:global)add(v);
        for(auto v:choice)add(v);
        add(ghr); return h;
    }
    uint64_t bits() const {
        unsigned lb=0,gb=0; for(unsigned x=nl;x>1;x>>=1)++lb;
        for(unsigned x=std::max(ng,nc);x>1;x>>=1)++gb;
        return 2ULL*(nl+ng+nc)+uint64_t(nh)*lb+gb;
    }
};
struct History {
    const unsigned owner, bank;
    const uint64_t generation;
    const uint32_t gh, index, lh;
    const bool lp, gp, uncond;
    bool speculated=false;
    History(unsigned o,unsigned b,const Bank &s,uint64_t pc,bool u)
      : owner(o),bank(b),generation(s.generation),gh(s.ghr),
        index(u?~0U:unsigned(pc&(s.nh-1))),
        lh(u?~0U:s.history[index]&(s.nl-1)),
        lp(u||s.local[lh]>1),gp(u||s.global[gh&(s.ng-1)]>1),uncond(u) {}
};
class Core {
  public:
    const std::string mode;
    std::vector<Bank> banks;
    unsigned lastProtected=0;
    uint64_t live=0;
    unsigned lastSelection=0;
    std::map<unsigned,std::pair<uint64_t,uint64_t>> suspended;
    std::map<std::string,uint64_t> counts;
    explicit Core(const std::string &m):mode(m) {
        if (m=="P0") banks.emplace_back();
        else if(m=="P0M"||m=="P1") { for(int i=0;i<3;++i)banks.emplace_back(); }
        else if(m=="P2"||m=="P3") {
            for(int i=0;i<2;++i) {
                if(m=="P2")banks.emplace_back(1024,1024,4096,4096); else banks.emplace_back();
            }
            banks.emplace_back();banks.emplace_back();
        } else throw std::runtime_error("unsupported isolation mode");
    }
    unsigned bankFor(unsigned d) const {
        if(d>3)throw std::runtime_error("invalid ownership domain");
        if(mode=="P0")return 0;
        if(mode=="P0M"||mode=="P1")return d==3?1:(d==0?2:0);
        return d==1?0:(d==2?1:(d==3?2:3));
    }
    void count(const char *phase,unsigned owner,unsigned bank) {
        if(bank!=bankFor(owner))throw std::runtime_error("bank routing violation");
        ++counts[std::string(phase)+"/d"+std::to_string(owner)+"/b"+std::to_string(bank)];
    }
    void legacy(const char *phase,unsigned owner) { count(phase,owner,0); }
    History *create(unsigned owner,uint64_t pc,bool uncond) {
        unsigned b=bankFor(owner);
        if((mode=="P2"||mode=="P3")&&(owner==1||owner==2)&&owner!=lastSelection) {
            if(lastSelection) {
                auto old=bankFor(lastSelection);
                suspended[old]={banks[old].writes,banks[old].hash()};
            }
            auto i=suspended.find(b);
            if(i!=suspended.end()) {
                if(i->second.first==banks[b].writes) {
                    if(i->second.second!=banks[b].hash())throw std::runtime_error("private state lost on reentry");
                    ++counts["retention/unchanged_reentry"];
                } else ++counts["retention/original_owner_updates_while_suspended"];
            }
            lastSelection=owner;
        }
        if(mode=="P1"&&(owner==1||owner==2)&&owner!=lastProtected) {
            if(lastProtected) {
                banks[0].reset();++counts["resets"];
                counts["reset_bits"]+=banks[0].bits();
            } else ++counts["initial_activation"];
            lastProtected=owner;
        }
        count("predict",owner,b);++live;++counts["allocated"];
        return new History(owner,b,banks[b],pc,uncond);
    }
    bool prediction(const History &h) const {
        const auto &s=banks.at(h.bank);
        return h.uncond ? true : (s.choice[h.gh&(s.nc-1)]>1?h.gp:h.lp);
    }
    bool stale(const History &h,const char *phase) {
        count(phase,h.owner,h.bank);
        if(h.generation==banks[h.bank].generation)return false;
        ++counts[std::string("stale/")+phase]; return true;
    }
    void speculate(History &h,bool taken) {
        if(h.speculated)throw std::runtime_error("duplicate speculative update");
        h.speculated=true;
        if(stale(h,"speculate"))return;
        auto &s=banks[h.bank];++s.writes;s.ghr=((s.ghr<<1)|taken)&s.mask();
        if(!h.uncond)s.history[h.index]=(s.history[h.index]<<1)|taken;
    }
    static void train(uint8_t &v,bool taken) { if(taken) {if(v<3)++v;} else if(v)--v; }
    void correct(History &h,bool taken) {
        if(stale(h,"recover"))return;
        auto &s=banks[h.bank];++s.writes;s.ghr=((h.gh<<1)|taken)&s.mask();
        if(!h.uncond)s.history[h.index]=(h.lh<<1)|taken;
    }
    void release(History *&h) {
        assert(h&&live);delete h;h=nullptr;--live;++counts["released"];
    }
    void commit(History *&h,bool taken) {
        if(!stale(*h,"commit")) {
            auto &s=banks[h->bank];++s.writes;
            if(!h->uncond&&h->lp!=h->gp)
                train(s.choice[h->gh&(s.nc-1)],h->gp==taken);
            train(s.global[h->gh&(s.ng-1)],taken);
            if(!h->uncond)train(s.local[h->lh&(s.nl-1)],taken);
        }
        release(h);
    }
    void squash(History *&h) {
        if(!stale(*h,"squash")) {
            auto &s=banks[h->bank];++s.writes;s.ghr=h->gh;
            if(!h->uncond)s.history[h->index]=h->lh;
        }
        release(h);
    }
    void dump(const std::string &prefix) const {
        std::ofstream f(prefix+".json");
        if(!f)throw std::runtime_error("isolation summary open failed");
        f<<"{\"mode\":\""<<mode<<"\",\"live\":"<<live<<",\"last_protected\":"<<lastProtected<<",\"counts\":{";
        bool first=true;for(const auto &v:counts) {if(!first)f<<',';first=false;f<<'"'<<v.first<<"\":"<<v.second;}
        f<<"},\"banks\":[";first=true;
        for(const auto &b:banks) {if(!first)f<<',';first=false;
            f<<"{\"local\":"<<b.nl<<",\"history\":"<<b.nh<<",\"global\":"<<b.ng<<",\"choice\":"<<b.nc
             <<",\"logical_bits\":"<<b.bits()<<",\"generation\":"<<b.generation<<",\"hash\":"<<b.hash()<<'}';}
        f<<"]}\n";
    }
};
} }
#endif
