#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
/* Dependent pointer chasing in 64-byte nodes. Odd multiplier permutes power-of-two node counts. */
static uint32_t nodes[32768][16] __attribute__((aligned(64)));
int main(int argc, char **argv) {
    unsigned count=argc>1 ? (unsigned)strtoul(argv[1],0,10) : 128;
    if(count<2 || count>32768 || (count&(count-1))) return 2;
    for(unsigned i=0;i<count;++i) nodes[(i*4051u)&(count-1)][0]=(((i+1)*4051u)&(count-1));
    volatile uint32_t (*memory)[16]=nodes;
    unsigned index=0; uint64_t sum=0;
    for(unsigned i=0;i<262144;++i) { index=memory[index][0]; sum+=index; }
    printf("STAGE0_CACHE bytes=%u sum=%llu\n",count*64,(unsigned long long)sum);
    return 0;
}
