#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <gem5/m5ops.h>
extern unsigned nested_v2(const volatile uint32_t*,const volatile uint32_t*);
extern unsigned reuse_v2_0(unsigned),reuse_v2_1(unsigned);
static volatile uint32_t nodes[32768][16] __attribute__((aligned(64)));
static volatile uint64_t sum;
static unsigned cursor;
__attribute__((noinline)) static void kernel_v2(char mode,unsigned iterations) {
    for(unsigned i=0;i<iterations;++i) {
        for(unsigned j=0;j<32;++j) cursor=nodes[cursor][0];
        unsigned value=nested_v2(&nodes[cursor][1],&nodes[(cursor+16384)&32767][1]);
        sum+=value;
        if(mode=='H') {
            sum+=reuse_v2_0(value);
            sum+=reuse_v2_1(value);
            sum+=reuse_v2_0(value);
        }
    }
}
int main(int argc,char **argv) {
    char mode=argc>1?argv[1][0]:'G';
    int simulated=argc>2 && strcmp(argv[2],"gem5")==0;
    if(mode!='G' && mode!='H') return 2;
    uint32_t state=0x12345678;
    for(unsigned i=0;i<32768;++i) {
        unsigned here=(i*4051u)&32767;
        nodes[here][0]=((i+1)*4051u)&32767;
        state^=state<<13; state^=state>>17; state^=state<<5;
        nodes[here][1]=state;
    }
    kernel_v2(mode,64);
    if(simulated) m5_work_begin(0,0);
    kernel_v2(mode,256);
    if(simulated) m5_work_end(0,0);
    printf("STAGE1_V2_%c sum=%llu\n",mode,(unsigned long long)sum);
    return 0;
}
