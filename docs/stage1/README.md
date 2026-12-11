# Stage 1 — speculative cache instrumentation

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
