# Stage 0 — trustworthy architecture baseline

**Validated infrastructure, not an isolation performance claim.** gem5 v26.0.0.0, upstream commit `fed0e07e930fecf1e73dce94dd44e69a5bf70c46`, was selected for inspectable O3 speculation, classic caches, request lifetimes and configurable predictor/replacement state. Simulation enables controlled mechanism experiments; matching real hardware is not established.

One X86 O3 core/thread, four-wide fetch/decode/rename/dispatch/issue/writeback/commit, ROB 192, LQ/SQ 32, fetch buffer 64 bytes and queue 32. Requested 3 GHz uses 333 ps ticks. L1I/L1D 32 KiB and L2 512 KiB, eight-way, 64-byte lines, LRU, no prefetchers. DDR4-2400, one channel/rank, 16 GiB backing. Tournament: 2,048 local counters/histories and 8,192 global/choice counters, all counters two-bit; SimpleBTB 4,096 entries, RAS 16, indirect predictor. Seed 5489. These experiments use syscall emulation.

| Whole-program test | Cycles | Instructions | IPC | L1I / L1D / L2 misses |
|---|---:|---:|---:|---|
| O3 hello | 239,122 | 130,857 | 0.547239 | 798 / 3,044 / 1,541 |
| Branch | 2,146,027 | 2,582,181 | 1.203238 | 885 / 3,111 / 1,637 |
| Pointer chase 8 KiB | 1,322,417 | 1,445,048 | 1.092732 | 900 / 3,227 / 1,793 |
| Pointer chase 128 KiB | 5,833,310 | 1,462,564 | 0.250726 | 899 / 267,285 / 3,713 |
| Pointer chase 2 MiB | 72,087,281 | 1,739,212 | 0.024126 | 898 / 298,008 / 296,618 |

Initialization/libc are included. Data working-set growth establishes cache sensitivity, not speculative pollution. Nine final runs succeeded. Three branch executions matched all 1,700 non-host counters, including 54,072 mispredictions and checksum 1750240. Native checksums, retained conditional assembly, generated configurations, parser edge cases, hits+misses identities and IPC/CPI reconciliation establish a baseline before adding observers. Host-dependent rates are excluded from determinism.

[Report](../../reports/STAGE0_REPORT.md), [status](../../reports/STAGE0_STATUS.json), [configuration](../../configs/baseline/README.md), [branch source](../../benchmarks/source/branch.c), [compact data](../data/stage0.csv), [reproduction](../reproducibility/README.md).
