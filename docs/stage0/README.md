# Stage 0 — trustworthy architecture baseline

## Key Findings, Insights and Implications

* Infrastructure validation established a pinned O3/cache reference, not isolation performance: three branch runs match 1,700 non-host counters.
* Working-set sensitivity is real in this model, but the pointer chase is data-side evidence, not speculative instruction pollution.
* Independent native outputs and compatible statistic populations are prerequisites for later observer claims.
* SE cannot establish actual Linux process switching, motivating the later full-system gate.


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

## Detailed investigation

### 1. Motivation and research objective

The first stage addressed whether the experimental platform could support a credible architectural investigation at all. A difference in cache misses is not useful evidence if the processor configuration changes unintentionally, a benchmark produces the wrong answer, or repeated executions take different simulated paths for unexplained reasons. We therefore treated environment construction, workload correctness and counter interpretation as experimental prerequisites. The objective was a reproducible reference against which later instrumentation and predictor modifications could be compared, rather than an early claim about isolation overhead.

### 2. Architectural fundamentals and parameter choices

Out-of-order execution separates instruction fetch, issue and retirement. Four-wide stages permit concurrent work, while the 192-entry reorder buffer bounds the number of in-flight operations whose results have not retired. The 32-entry load and store queues limit memory operations independently of that buffer. These resources matter because branch recovery and cache latency can overlap with useful execution. A cache miss therefore cannot generally be converted into a fixed cycle penalty. The recorded configuration, rather than a processor marketing label, defines the architecture evaluated here.

The hierarchy deliberately includes separate first-level instruction and data caches and a shared lower level. Eight-way placement gives replacement policy a meaningful choice among candidates; 64-byte lines define allocation, conflict and footprint units. Disabling prefetchers avoids attributing prefetch-induced behavior to the demand-fetch mechanism under study. The memory size matches the configured DDR device geometry. These choices establish a controlled platform; they were not selected through an optimization sweep and do not imply that the results represent every commercial processor.

### 3. Problems inherited from the project proposal

The original research question connected speculative prediction with cache replacement, but it did not yet specify a validated execution environment. Several concepts could otherwise be conflated: architectural instructions versus micro-operations, branch direction errors versus other control errors, and cache accesses versus fills. Stage 0 began separating those populations. It also established that syscall emulation supplies an application execution environment without a simulated Linux scheduler, a limitation that later required full-system execution for domain-switch claims.

### 4. Alternatives considered

The project assessed benchmark families including SPEC, PARSEC, GAP, MiBench, Embench and NAS in the retained feasibility documentation. A large licensed suite would not automatically solve correctness, input selection or instruction-cache pressure. No legitimate SPEC source license was established, so licensed workloads were not acquired through unofficial mirrors. Small infrastructure programs were preferable for the first acceptance gate because their expected outputs and working sets could be checked independently before expensive application execution. Application diversity was deferred to a later feasibility stage.

### 5. Why this simulator and initial workload set

Pinned gem5 source exposes the branch predictor, O3 frontend and classic cache implementation, allowing later instrumentation to follow actual lifetimes rather than infer them from aggregate counters. Ubuntu under WSL2 supplied the Linux compiler/runtime required by the X86 build. Native-filesystem build storage reduced the cost of compiler-intensive work compared with building through the Windows mount. Release selection and a full upstream commit identifier prevent a moving development branch from silently changing the reference. Only X86 was enabled for the research configuration; classic caches, not Ruby, instantiate the measured hierarchy.

### 6. Environment and build methodology

Dependency versions were recorded after the user completed the authorized privileged installation. The environment included GCC/G++ 13.3.0, Python 3.12.3 and SCons 4.5.2, with exact package manifests retained. Build concurrency was capped to preserve memory headroom. The executable fingerprint distinguishes the compiled reference from later instrumented binaries; source cleanliness was checked before accepting it. This provenance is stronger than recording only a release name, although it does not constitute a second independent clean-room build on another machine.

### 7. Benchmark implementation architecture

Hello separates basic execution from O3 behavior: the initial simple timing run establishes that a static binary starts and exits correctly, followed by an O3 version. The branch benchmark preserves real conditional instructions and volatile updates rather than relying on source-level conditionals that an optimizer might remove. Its native checksum is an output oracle. The cache benchmark uses dependent pointer chasing over controlled working sets, making memory-latency sensitivity visible without assuming that a source array size equals observed cache traffic. Initialization and library execution remain part of the whole-program population.

### 8. Validation algorithm

```text
for each named infrastructure run:
    require expected exit and independently checked output
    parse generated configuration and exact statistic names
    reconcile accesses with compatible hits and misses
    compare derived IPC/CPI with native reported quantities
for the repeated branch reference:
    compare every selected non-host counter exactly
    retain host timing separately
```

The parser handles multiple dumps, non-finite values, duplicate keys and truncation explicitly. Missing information is not converted indiscriminately to zero. This becomes important in later stages where different statistic families count different request classes.

### 9. Experimental design and boundaries

The final acceptance set contains nine successful runs, including three identical branch executions. The cache working sets are 8 KiB, 128 KiB and 2 MiB, spanning a small first-level-resident case, a larger hierarchy-sensitive case and a substantially larger case. These are infrastructure probes, not representative application inputs. There is no warm-up/ROI equivalence claim between a whole-process baseline and later marked kernels: different measurement boundaries include different initialization and termination work. Comparisons in this stage use their explicitly recorded whole-process boundaries.

### 10. Correctness and determinism criteria

A normal simulator exit alone was insufficient. Output comparison, generated configuration verification and statistics reconciliation were all required. Eight O3 configuration files were checked against the intended component parameters. Three branch repeats match all 1,700 compared non-host counters, including cycles and architectural instruction counts. Host duration and rates were excluded because operating-system scheduling and filesystem effects can change those independently of simulated execution. Repeat equality establishes deterministic replay of the pinned setup; it is not statistical replication across independent workload samples.

### 11. Numerical results and working-set sensitivity

The table above shows a marked change from the 8 KiB pointer chase to the 2 MiB case. Cycles rise from 1,322,417 to 72,087,281, IPC falls from 1.092732 to 0.024126, and lower-level misses rise from 1,793 to 296,618. The 128 KiB point has many first-level data misses but far fewer L2 misses than the 2 MiB point. This distinguishes first-level capacity sensitivity from the much more costly behavior when the lower cache also fails to retain the working set. It verifies that the hierarchy responds meaningfully to workload size.

### 12. Interpretation without overclaiming

These observations support the use of the platform for controlled cache experiments, but they do not measure speculative instruction-cache pollution. The pointer chase is primarily a data-side sensitivity test. Likewise, the branch benchmark's 54,072 mispredictions do not specify how many useless instruction lines were fetched or how often those lines displaced useful code. Those missing relationships motivated the request-level observer in Stage 1. The role of the baseline was to make later changes interpretable, not to answer the final research question prematurely.

### 13. Setup difficulties and resolutions

Initial environment access and sudo authentication required user action. A post-build version check used an unsupported option and was corrected to the release's supported build-information command without rebuilding. Optional disassembly/diagnostic libraries were not treated as mandatory when existing tools sufficed. The configuration also exposed a small timing representation issue: requested 3 GHz becomes a 333 ps tick period, approximately 3.003 GHz. Retaining native cycles avoids introducing a hidden conversion discrepancy. Warnings and their implications remain in the original report instead of being suppressed.

### 14. Limitations

The baseline is single-core, deterministic, synthetic and largely whole-program. Ignored or partially modeled SE syscalls limit broad operating-system conclusions. No side-channel, timing-security or physical implementation claim follows from the successful tests. Package manifests identify the accepted environment but cannot guarantee that future package repositories supply identical binaries. Small microbenchmarks establish controllability, not general workload representativeness.

### 15. Lessons carried forward

The main lesson was to validate instrumentation against an unchanged reference before relying on its new categories. A second lesson was that counter definitions must follow implementation semantics rather than convenient labels. A third was that real process isolation requires actual operating-system transitions, which SE cannot provide. These conclusions directly shaped Stage 1 equivalence tests and the later full-system feasibility gate.

### 16. Reproduction and evidence navigation

The [historical report](../../reports/STAGE0_REPORT.md) retains the complete acceptance record and executable fingerprint. [Configuration documentation](../../configs/baseline/README.md), [benchmark sources](../../benchmarks/source/branch.c), [compact baseline measurements](../data/stage0.csv) and [reproduction guide](../reproducibility/README.md) connect the narrative to concrete artifacts. Expensive build/run commands are documented for future authorized reproduction only. No baseline experiment was rerun for this documentation expansion.
