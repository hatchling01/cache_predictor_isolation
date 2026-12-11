#include <iostream>
#include <map>
#include <sstream>
#include "isolation_core.hh"
using namespace gem5::isolation;
int main(int argc,char **argv) {
    if(argc!=2)return 2;
    Core core(argv[1]);std::map<unsigned,History*> histories;
    std::string line;
    while(std::getline(std::cin,line)) {
        std::istringstream in(line);char op;unsigned id=0,d=0,u=0;uint64_t pc=0;in>>op;
        if(op=='n') { in>>id>>d>>pc>>u;if(histories.count(id))return 3;
            auto *h=core.create(d,pc,u);histories[id]=h;
            std::cout<<core.prediction(*h)<<' '<<h->owner<<' '<<h->bank<<' '<<h->generation;
        } else if(op=='g') {in>>id;const auto &b=core.banks.at(id);std::cout<<b.nl<<' '<<b.nh<<' '<<b.ng<<' '<<b.nc<<' '<<b.bits();
        } else if(op=='h') {in>>id;const auto &b=core.banks.at(id);std::cout<<b.hash()<<' '<<b.ghr<<' '<<b.generation;
        } else if(op=='v') {char type;in>>id>>type>>d;const auto &b=core.banks.at(id);
            std::cout<<(type=='l'?unsigned(b.local.at(d)):(type=='g'?unsigned(b.global.at(d)):(type=='c'?unsigned(b.choice.at(d)):b.history.at(d))));
        } else if(op=='t') {in>>line;std::cout<<core.counts[line];
        } else if(op=='b') {std::cout<<core.banks.size()<<' '<<core.live;
        } else {
            in>>id>>u;auto *&h=histories.at(id);
            if(op=='s')core.speculate(*h,u);
            else if(op=='r')core.correct(*h,u);
            else if(op=='c')core.commit(h,u);
            else if(op=='x')core.squash(h);
            else return 4;
            if(op=='c'||op=='x')histories.erase(id);
            std::cout<<core.live;
        }
        std::cout<<std::endl;
    }
    return core.live?5:0;
}
