#include <stdint.h>
#include <stdio.h>
/* Volatile side effects and disabled if-conversion preserve conditional jumps. */
static volatile uint64_t sum;
__attribute__((noinline)) static void branches(void) {
    uint32_t state = 0x12345678u;
    for (unsigned i=0; i<100000; ++i) {
        state ^= state << 13; state ^= state >> 17; state ^= state << 5;
        if (state & 1u) sum += 3; else sum += 7;
        if ((i & 31u) < 24u) sum += 11; else sum += 17;
    }
}
int main(void) { branches(); printf("STAGE0_BRANCH sum=%llu\n", (unsigned long long)sum); return 0; }
