#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <gem5/m5ops.h>
#include "paths.h"
static volatile uint64_t sum;
static volatile uint32_t memory[131072];
static uint32_t random_state=0x12345678;
static uint32_t random_next(void) {
    uint32_t x=random_state; x^=x<<13; x^=x>>17; x^=x<<5;
    return random_state=x;
}
__attribute__((noinline)) static void kernel(char mode,unsigned reps) {
    uint32_t index=7;
    for(unsigned i=0;i<reps;++i) {
        uint32_t x=random_next();
        if(mode=='A') { if((i&255)!=255) sum+=3; else sum+=7; }
        else if(mode=='B') { if(x&1) sum+=3; else sum+=7; }
        else if(mode=='C') { if(x&1) sum+=path_table[0](x); else sum+=path_table[8](x); }
        else if(mode=='D') { for(unsigned j=0;j<64;++j) sum+=capacity_table[j](j); }
        else if(mode=='E') { for(unsigned j=0;j<9;++j) sum+=conflict_table[j](j); }
        else {
            for(unsigned j=0;j<16;++j) index=memory[index&131071];
            uint32_t flag=memory[index&131071];
            if(flag&1) {
                if(mode=='G' && (x&2)) sum+=path_table[3](x);
                else sum+=spill_table[0](x);
            } else {
                if(mode=='G' && (x&4)) sum+=path_table[11](x);
                else sum+=spill_table[1](x);
            }
            if(mode=='H') sum+=path_table[0](x)+path_table[8](x);
        }
    }
}
int main(int argc,char **argv) {
    char mode=argc>1 ? argv[1][0] : 'A';
    int simulated=argc>2 && strcmp(argv[2],"gem5")==0;
    if(mode<'A'||mode>'H') return 2;
    if(mode>='F') for(unsigned i=0;i<131072;++i) memory[i]=random_next()&131071;
    kernel(mode, mode=='D' ? 2 : 64); /* warm-up, state retained */
    if(simulated) m5_work_begin(0,0);
    kernel(mode, mode=='D' ? 12 : (mode=='E' ? 128 : (mode>='F' ? 128 : 8192)));
    if(simulated) m5_work_end(0,0);
    printf("STAGE1_%c sum=%llu\n",mode,(unsigned long long)sum);
    return 0;
}
