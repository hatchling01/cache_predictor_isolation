"""Documentation text used by the offline closure generator; no experiments."""
PAGES = {
'stage0': '''# Stage 0 — trustworthy architecture baseline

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
''',
'stage1': '''# Stage 1 — speculative cache instrumentation

**Validated request-level association, not causal pollution.** Aggregate counters cannot identify which predictions preceded a request or whether its instruction consumers eventually retired. Stable request/clone-parent IDs connect fetch ancestry to branch prediction, resolution, recovery, commit and discard. The observer records cache commands, MSHR allocation/merge, accepted lower transactions, fills, invalid allocations, valid evictions, invalidations and replacement touches/resets. Off/aggregate/trace modes separate equivalence, broad measurement and expensive provenance.

![Observed lifecycle](../figures/02_instrumentation.svg)

Figure 2: conceptual source-grounded lifecycle. Categories are no relevant ancestry, confirmed, wrong-associated, mixed and unknown. Mixed retired/discarded consumers stay mixed; pending/ambiguous origins stay unknown. Merges do not establish exclusive wrong-path bytes. ROI resets preserve resident state and outstanding requests; crossing origins remain explicit.

The baseline branch trace has 6,496,103 events, 519,448 virtual fetch creations and 519,423 L1I accesses. Predictions/resolutions/committed/discarded populations are 519,132 / 410,422 / 383,617 / 135,514. Mean paired prediction-resolution latency is 3,659.067338 ticks (10.988 cycles), with 79.0593% pairing coverage. L1I provenance coverage is 93.9458%, leaving 6.0542% mixed/unknown.

**Measured:** 195 wrong-associated L1I fills, 58 valid evictions and 126,645 metadata touches. A conservative nonmerged subset contains 175 fills and 51 evictions after matching fetch squash. Later committed requests hit those resident allocations 8,643 times on 92 unique lines; one first later miss targets a previously wrong-associated victim. This demonstrates association, lifetime and reuse, not avoidable misses or a causal cycle penalty.

Validation includes independent unfiltered timestamp-LRU replay, 342 native accounting checks, 495 event partitions, 90 metadata partitions and 16 lossless trace checks. Twelve original/off/aggregate/trace comparisons match outputs/non-host counters. Eight component tests and directed A–F plus corrected G/H-v2 pass; original G/H negatives remain preserved. Branch host times original/off/aggregate/trace: 4.404 / 4.387 / 4.757 / 29.873 s, single trials, not confidence intervals.

| Whole-program application | Instructions | Cycles | IPC | Branch MPKI | L1I / L1D / L2 MPKI |
|---|---:|---:|---:|---:|---|
| Dijkstra | 48,924,484 | 30,006,142 | 1.63048 | 1.13804 | 0.0232195 / 1.13863 / 0.0583348 |
| Patricia | 69,555,915 | 63,951,859 | 1.08763 | 6.50071 | 15.2438 / 0.951925 / 0.312439 |
| qsort | 14,949,628 | 19,448,432 | 0.76868 | 6.65695 | 0.0773932 / 31.5293 / 5.5386 |

Independent native outputs pass. Patricia has 1,060,298 L1I misses and 1,033,368 valid evictions. These are application feasibility baselines, **not application isolation–replacement experiments**.

[Report](../../reports/STAGE1_REPORT.md), [source manifest](../../patches/stage1/current.json), [lifecycle map](../microarchitectural_event_lifecycle.md), [ROI semantics](../roi_methodology.md), [provenance](../speculative_provenance.md), [commands](../STAGE1_README.md), [compact data](../data/stage1.csv).
''',
'stage2a': '''# Stage 2A — full-system Linux execution

**Feasibility validated.** SE lacks simulated kernel scheduling/address-space transitions. Changing gem5 ThreadID or swapping an SE program cannot establish OS domain isolation. Existing Stage 1 gem5 boots Linux 5.4.49 / Ubuntu 18.04; KVM accelerates preparation and checkpoints, then O3 measures the controlled workload. Atomic preparation was measured but too expensive; it was not substituted for the accepted KVM path. `m5.simulate(0)` after restore handles startup before takeover.

The board keeps 16 GiB backing while Linux sees `mem=512M`. Two forked processes pinned to CPU 0 alternate through blocking pipes. Independent ftrace corroborates all twelve turns and 24 work markers: 51 switches overall, 11 direct A/B switches. Final A/B values 588 / 15295377651975089524 match independent arithmetic. Marked bodies total 4,600 user instructions / 5,273 cycles.

| Accepted historical run | Host seconds | Peak RSS KiB |
|---|---:|---:|
| KVM boot + O3 | 93.849 | 381,184 |
| Restore off | 90.671 | 17,032,960 |
| Targeted restore | 245.069 | 17,033,728 |

Both restores match 43,184 non-host counters with zero differences. Checkpoint creation took 28.121 s and 62,036,139 bytes; restored instantiation took 34.433 s. Downloads/unpack/checksums historically cost 142.591 s. No such work was repeated for closure.

A bounded trace observes CR3 at `load_new_mm_cr3`; ExecAsid remains zero. CR3 writes are not process switches: threads share address spaces, kernel tasks borrow mm, and KPTI can introduce alternate roots. The accepted guest uses nopti/nokaslr. Guest ftrace clocks are not equated with gem5 ticks.

**Cold restore semantics:** classic cache serialization stores `bad_checkpoint`, not resident data/LRU timestamps. Accepted checkpoints mark it false and construct replacement metadata afresh. Repeatability is pinned architectural state plus cold-start/warm-up prefix, not preserved predictor/cache contents. Original setup failures (APIC/IDE, startup ordering, Atomic cost) remain documented rather than relabeled as samples.

[Report](../../reports/STAGE2A_REPORT.md), [status](../../reports/STAGE2A_STATUS.json), [FS setup](../full_system_setup.md), [domain semantics](../execution_domain_semantics.md), [configuration](../../configs/experiments/stage2a/full_system.py), [source](../../benchmarks/source/stage2a/alternating.c), [validation](../../results/processed/stage2a/validation.json).
''',
'architectural_analysis': '''# Evidence-driven architectural interpretation

**Interpretation, not additional experiments.** Predictor choices alter fetch paths, timing and request interleaving. Cache hit touches alter future victim order; accepted misses can fill/evict after recovery. Event ancestry and future usefulness are different properties. This permits interaction even when predictor and cache metadata are physically distinct.

A highlights relearning/reset and switching overhead; P1's zero modeled physical reset latency is optimistic. B opposing shared-PC patterns are consistent with destructive conditional sharing; private-state gains in aggregate control errors do not independently separate direction from target errors. C exposes history geometry: halving entries also narrows history and changes aliasing/learning, so smaller banks can occasionally win. D combines 65,540-byte code, 1,024 branches and severe BTB/history index sharing; high pressure need not provide reusable lines that another policy can retain.

Stage 3A C reduces L1I misses and both absolute ROI times while increasing relative isolation overhead. Minimizing misses is not equivalent to minimizing that ratio. D's null result must be preserved, not promoted to a successful mitigation. Rankings depend on pattern, interval, geometry and execution scope.

![Logical storage](../figures/05_storage.svg)

Figure 5: persistent conditional-predictor bits including kernel/unknown banks and registry control. P0 is counted once. Variable saved routing/recovery tags are separate. These are logical encodings, not SRAM area, energy or timing closure.

Shared caches, BTB/RAS/indirect state and scheduling remain possible channels. Conditional-table noninterference is not whole-core timing noninterference or Spectre immunity. Ownership labels are not general Linux security principals. Proposed adaptation must retain the selected isolation guarantee rather than trade it for speed.

[Isolation architecture](../stage2b/README.md), [exact model](../interaction_model/README.md), [proposed controller](../mitigation_design/README.md), [limits](../limitations/README.md).
''',
'mitigation_design': '''# Proposed adaptive, isolation-aware L1I replacement

**PROPOSED ONLY — not implemented, compiled, simulated or validated.** The evidence compares static LRU/SRRIP, not adaptation. C motivates reuse-sensitive retention; D warns that miss pressure alone is insufficient. No expected speedup or security benefit is assigned.

![Conceptual controller](../figures/14_proposed.svg)

Figure 14: conceptual L1I controller using current/past signals within a fixed predictor isolation mode, not a validated microarchitecture.

Candidate hardware signals: instruction misses/accesses, committed-code reuse buckets, evicted-line refetch, fetch starvation, branch recoveries and owner transitions. Eventual offline wrong-path labels are unavailable online; unresolved/mixed requests must remain explicitly uncertain. Place a slow epoch controller beside the L1I tag/replacement interface, with original-owner attribution and protected controller counters.

Illustrative metadata: 512 lines × two RRPV bits = 1,024 bits, plus recency state if both rankings are retained. Eight 16-bit epoch counters per two protected domains add 256 bits; two 2-bit policy states add four bits. This is an example encoding, not a complete hardware cost: comparators, tags, pending requests, K/U rules, update energy and mux delay remain unmeasured. Metadata conversion requires parallel state or deliberate cold initialization; never reinterpret timestamps as RRPVs.

```text
at each bounded epoch, with predictor isolation unchanged:
    accumulate past/current original-owner counters
    if insufficient samples or unknown ownership: retain conservative setting
    elif recurrent evicted-code reuse and fetch stalls: favor retention
    elif sustained streaming and little reuse: limit retention
    apply hysteresis and minimum dwell time
    never relax predictor isolation guarantees
```

Shared adaptation itself may leak or couple domains. Consider per-domain state, bounded updates and fixed control epochs; counter partitioning does not secure the shared cache. Future authorized evaluation would compare both static policies, model transition/area/latency costs, vary independent inputs and intervals, measure reuse and frontend bottlenecks, validate FS provenance and examine adversarial channels. None is completed here.
''',
'limitations': '''# Scientific scope and unresolved questions

Established: reproducible X86 baseline; SE request-level ancestry with explicit mixed/unknowns; real FS scheduling; cooperative online ownership and generation-safe conditional banking; 66 aggregate cases; four matched SRRIP comparisons and six exact interaction identities.

Not established:

* General Linux isolation: two trusted registered processes, one coupled thread, nopti/nokaslr, no address reuse; shared-mm/KPTI/exec/multicore are unsupported.
* Complete predictor isolation: BTB, RAS and indirect state remain shared, as do caches/TLBs and scheduling.
* Physical reset cost: P1 has no clearing latency/energy/area model.
* Detailed FS causal wrong-path attribution or exact first-instruction-after-reset recovery: planned traces were deferred; Stage 1 SE provenance cannot replace them.
* Application interaction results: Dijkstra/Patricia/qsort are baseline feasibility only. Stage 3A has controlled C/D, one input each, two modes and one alternative policy.
* Independent statistical replication/confidence intervals: deterministic replay is not a sample population.
* Per-process cache cost: counters are system-wide and can include interrupts; conditional-control errors include target effects.
* Predictive regression or causal per-miss penalties: four new cases establish exact contrasts, not such models.
* Adaptive mitigation effectiveness: proposed only.

Later post-exit CR3-reuse evidence qualifies the old Stage 2B whole-envelope 14-reset interpretation. The original report remains historical evidence; no complete P1 ledger is invented. Stage 2C holds both processes alive. Deferred stages are not completed.

**Publication blocker:** an existing 111.8 MB trace occurs in Git history, exceeding GitHub's ordinary 100 MB file limit. Index exclusion does not remove the historical blob. History rewriting is prohibited here; publishing this exact history needs a separately reviewed archival/LFS or clean-release strategy. No remote or push is configured. Historical metadata may contain machine-local paths; sanitized submission copies replace the known host username without changing original evidence. Third-party image/kernel redistribution rights are not granted by local availability.
'''
}
