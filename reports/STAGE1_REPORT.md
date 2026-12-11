# Stage 1 consolidated report

Stage 1: **PASS within the explicitly validated request-level provenance scope**. All twelve acceptance criteria are supported below. This is not a claim of exclusive byte-level wrong-path classification, causal cycle cost, security isolation or general workload performance. Mixed, merged and unknown origins remain visible. Stage 0 remains preserved. Stage 2 has not begun.

## Implementation and source provenance

Pinned gem5 v26.0.0.0 upstream: `fed0e07e930fecf1e73dce94dd44e69a5bf70c46`.
Instrumented source: `6beab15986c8198fadbc4c7fb0eb1d6ba6b72242`.
Reference executable SHA256: `a1b5d72727e85d1edbb1ade52726d24d20a5430d2646c4094b343a63683bf2ea`.
Instrumented executable SHA256: `66634163e7d62823559a8e8cd00e5bbea3d54fce93d18fd95fd91a4742f86d47`.
The full patch and its hash are in `patches/stage1/current.json`. A separate worktree and independently stored build directory preserve the original binary. Modified-dependent compilation succeeded; reconstructing the complete saved patch against clean pinned source produced identical hashes for all ten modified source files. A second full clean compilation was not performed. `scripts/build/build_stage1.sh` supports a source-directory override for reproduction.

Host-only off/aggregate/trace instrumentation observes BPredUnit prediction, IEW actual resolution, fetch recovery/completion and instruction consumers, O3 commit, classic cache command outcomes, MSHR allocation/merge, accepted lower transactions, response/fill, victim selection, invalid allocation, valid eviction, invalidation and replacement touch/reset. A Request extension carries stable IDs and parent IDs across clones. Read-only LRU snapshots distinguish value-changing writes from idempotent operations. Exact ROI host markers add no simulated events. No policy, RNG, predictor update semantics or architectural instruction behavior was changed. Detailed source/file/function/lifetime mappings and the event diagram are in `docs/microarchitectural_event_lifecycle.md`; observer operation and limitations are in `docs/instrumentation_design.md` and `docs/speculative_provenance.md`.

## Acceptance evidence

1. **PASS** — 138 original tracked artifacts and reference executable hashes preserved; environment/stage1_integrity.json.
2. **PASS** — Separate instrumented worktree compiled successfully; logs/stage1/build.log; clean-patch reconstruction matches ten source files.
3. **PASS** — 12 original/off/aggregate/trace comparisons across four Stage 0 workloads; no architectural or output differences.
4. **PASS** — Prediction, IEW resolution, recovery, retirement and discard populations reconciled; eight independent Python tests.
5. **PASS** — All cache levels reconcile against compatible native counters; L1I independent unfiltered LRU replay.
6. **PASS** — Request-level ancestry and consumer provenance established; baseline L1I coverage 93.9458%; mixed and unknown retained.
7. **PASS** — 342 native accounting checks; 495 event partitions; 90 metadata partitions; 16 lossless trace checks.
8. **PASS** — A-F original directed tests and G/H version 2 demonstrate all eight intended behaviors; original G/H negatives retained.
9. **PASS** — Three dumps and exact ROI markers validated; resident cache state preserved and crossing requests explicitly retained.
10. **PASS** — Full-system Linux actual scheduler transitions recommended; source-grounded explicit-transition alternative documented.
11. **PASS** — Three MiBench applications compiled, simulated and independently output-validated.
12. **PASS** — Scripts, patches, manifests, raw statistics, local lossless traces, figures, reports and inventory preserved.

## Equivalence and independent accounting

Thirty simulations completed successfully, plus one preserved failed enabled Hello probe. The four Stage 0 branch/cache workloads were run with the original executable and instrumented off, aggregate and trace modes. All twelve complete non-host counter and output comparisons pass; branch comparisons include 1,700 counters. The fresh reference outputs also match preserved Stage 0 measurements. A corrected Hello probe matches all 1,702 comparable counters. Host time is excluded from architectural equivalence.

All 342 main native accounting checks pass, in addition to 112 equivalence-run accounting checks. Fifteen successful detailed traces reconcile aggregate/event counters, request identities and the independent unfiltered set/way/timestamp LRU model. Integrity checks pass for 495 exhaustive event partitions, 90 metadata-value partitions, 30 manifest hash sets and eight distinct workload binaries. Eight Python tests pass; Python compilation and syntax checks on thirteen shell scripts pass. Native `overallHits/Misses` sum selected demand/prefetch classes, while observer accesses cover all commands: reconciliation uses compatible per-command native totals. A zero-suppressed registered count is derived as zero only when registration is independently established in another dump of that run; such keys are explicitly listed. No arbitrary missing metric is silently replaced with zero.

## Actual speculative and cache observations

The whole-program reference branch trace contains 6,496,103 events, 519,448 virtual fetch-request creations and 519,423 L1I accesses. It records 519,132 predictions, 410,422 executed resolutions, 383,617 committed branches and 135,514 discarded predictions, with one pending prediction. These populations differ and are not interchangeable. Maximum observed unresolved branches is 27. Prediction-to-IEW-resolution pairing coverage is 79.0593%; mean paired latency is 3,659.067338 ticks (10.988 CPU cycles at 333 ticks/cycle), and the maximum is 443,223 ticks. Committed-pair mean is 3,750.449425 ticks (11.263 cycles). Latency figures separately label whole-run and ROI-contained pairs.

L1I ancestry attribution coverage is 93.9458%, leaving 6.0542% mixed/unknown. Eligible request-level categories include no relevant ancestry, subsequently confirmed ancestry and mispredicted-branch-associated origins; they do not certify every byte in a fetch exclusively wrong-path. The branch trace contains 195 wrong-associated L1I fill calls and 58 valid evictions. In a stricter nonmerged subset, 175 of those fills and 51 evictions occur after the matching actual fetch squash, although their originating request was created earlier. `post_squash_effects.json` preserves twelve concrete request/ancestor/event/tick examples. This verifies requests and cache effects can outlive recovery.

There are 126,645 wrong-associated L1I metadata touch operations; actual timestamp changes and same-value writes are separately tabulated. Later committed instruction requests hit 8,643 times on 92 unique physical line addresses while observed wrong-associated allocations remain resident. One first later miss targets a previously wrong-associated victim. These establish observed association, residency and reuse, not that an eviction caused an avoidable miss or a measurable cycle penalty. No filtered shadow-cache counterfactual was used. The independent shadow model validates the identical unfiltered stream only; timing and execution feedback would limit any later replay counterfactual.

## Directed validation and ROI

All rows below measure only the marked ROI. Native outputs match simulated outputs. MPKI denominators are retired ROI instructions; the full raw-count columns are in `summary.csv`.

| Workload | Retired instructions | Cycles | IPC | Branch MPKI | L1I MPKI | L1D MPKI | L2 MPKI | L1I valid evictions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| directed/A | 172064 | 98533 | 1.74626 | 0.249907 | 0.0174354 | 0 | 0.00581179 | 1 |
| directed/B | 167969 | 151649 | 1.10762 | 24.57 | 0.011907 | 0 | 0 | 1 |
| directed/C | 397342 | 245176 | 1.62064 | 10.3563 | 0.00503345 | 0 | 0 | 1 |
| directed/D | 783593 | 416009 | 1.8836 | 0.97372 | 15.7212 | 0 | 0.00127617 | 12318 |
| directed/E | 52896 | 44868 | 1.17892 | 17.0523 | 19.3587 | 0 | 0 | 1024 |
| directed/F | 536919 | 149134 | 3.60025 | 0.325934 | 0 | 0.0558743 | 0 | 0 |
| directed/G | 272015 | 79329 | 3.42895 | 0.900686 | 0 | 0.110288 | 0 | 0 |
| directed/H | 544983 | 152665 | 3.5698 | 0.321111 | 0 | 0.0550476 | 0 | 0 |
| directed_v2/G | 66583 | 2026282 | 0.0328597 | 7.70467 | 0.0450565 | 134.464 | 126.954 | 2 |
| directed_v2/H | 109847 | 2071264 | 0.0530338 | 4.61551 | 0.00910357 | 78.0358 | 76.9252 | 0 |

A/B distinguish predictable and difficult conditional branches (43 versus 4,127 ROI mispredictions). C observes distinct placed paths. D requests 1,024 distinct instruction lines in its ROI, exceeding the 512-line L1I capacity, with 12,319 native L1I misses. E observes 1,024 valid set-zero evictions with incoming requests tied to nine page-aligned conflict functions. F observes 157 wrong-associated ROI L1I accesses, all hits; zero new misses does not imply zero speculative activity.

Original G/H did not demonstrate the stricter intended nested ancestry / reuse-after-recovery behavior. Their negative validation and raw outputs remain. Separate version 2 uses a dependent load chain and two aligned assembly conditionals. G observes both explicit conditional ancestors concurrently, maximum twelve unresolved branches, and 510 controlled recoveries. H observes both conditional ancestors, maximum six unresolved, 505 controlled recoveries, and 768 useful reuse requests after recovery. Independent expected checksums G=3104 and H=14016 match. Combined A-F plus G/H-v2 validation passes. Original `validate_directed.py` intentionally still reports its negative G/H checks; the consolidated validator is `validate_directed_v2.py`.

ROI attribution coverage ranges from 87.3255% (G-v2) to 99.8775% (D); mixed/unknown fractions are retained per event type. Resetting counters preserves warm cache/predictor state and does not drain outstanding traffic. For A, resident L1I lines remain 458 across the start reset and 459 across the end reset. Two accepted outstanding fetches cross the start and one crosses the end; two unresolved branches cross the start. One L1I allocation/fill in the ROI originates before the ROI. All three statistics dumps and exact trace markers are retained. Virtual request creations never observed entering L1I have explicitly unknown completion lifetimes and are not counted as accepted outstanding cache requests. See `docs/roi_methodology.md`.

## Applications

| Workload | Retired instructions | Cycles | IPC | Branch MPKI | L1I MPKI | L1D MPKI | L2 MPKI | L1I valid evictions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| applications/dijkstra | 48924484 | 30006142 | 1.63048 | 1.13804 | 0.0232195 | 1.13863 | 0.0583348 | 433 |
| applications/patricia | 69555915 | 63951859 | 1.08763 | 6.50071 | 15.2438 | 0.951925 | 0.312439 | 1033368 |
| applications/qsort | 14949628 | 19448432 | 0.76868 | 6.65695 | 0.0773932 | 31.5293 | 5.5386 | 437 |

All application rows are **whole-program aggregate** measurements. Three independent native validators pass; simulator outputs match native outputs. Source, build options, expected guest exit, input and binary hashes are preserved. Patricia has 1,060,298 L1I misses and 1,033,368 valid evictions; qsort has high data-cache and branch MPKI; Dijkstra has low instruction-cache MPKI. Whole-run distinct committed code footprints are 784, 810 and 1,067 lines for qsort, Dijkstra and Patricia respectively. These unique footprints are not temporal working sets. `docs/benchmark_characterization.md` explains selection, legitimate public source, notices, portability, library/IO effects and suitability limits. No aggregate application correlation is treated as speculative pollution causality.

## Execution-domain methodology

Recommend full-system X86 Linux with actual scheduler transitions as the primary later method for OS-domain claims. Explicit modeled transitions are feasible for a separately scoped controlled experiment, but require defined domain identity, address-space identity, transition order, outstanding speculation, predictor table/history ownership and shared-cache semantics. Thread/context IDs and changing an SE process do not establish an OS context switch. The inspected X86 CR3 path flushes non-global ITB/DTB entries; this is neither predictor isolation nor a complete domain-transition detector. No full-system boot or domain implementation is claimed. `docs/domain_isolation_feasibility.md` compares both approaches and costs.

## Host cost, storage and figures

Single-trial host timings are recorded separately, excluding compression/hash time. On the branch workload, original/off/aggregate/trace times are 4.404/4.387/4.757/29.873 seconds: aggregate is approximately 1.08 times reference and trace 6.78 times. Other workloads vary; ratios below one are measurement variation, not established speedups. There are no confidence intervals.

Sixteen locally retained gzip traces, including the failed partial probe, total 588,902,158 bytes from 5,170,921,787 uncompressed bytes. All compressed and decompressed SHA256 checks pass. Large gzip traces are deliberately excluded from Git, but remain under `results/raw/stage1`; `trace_storage.json/csv` inventories paths, sizes and both hashes. Reproduction must retain/copy these local artifacts or regenerate them. Per-run statistics, commands, seeds, executable/config/benchmark hashes and outputs are preserved alongside them.

Ten scientific figures are available as PNG and SVG under `results/figures/stage1`, with supporting CSVs: branch behavior, latency, misses/evictions, provenance, effects relative to resolution, metadata activity, coverage, equivalence, host overhead and applications. A standalone source-grounded event pathway is also included. Tables and plots explicitly label whole-program versus ROI populations. The before/after-resolution figure differs intentionally from the stricter after-fetch-squash evidence above.

## Errors, limitations and reproduction

`logs/stage1/INCIDENTS.md` preserves shell quoting and patch-anchor errors, failed upstream fetches, Patricia's obsolete unused RPC header, its expected exit 1, the failed first enabled probe caused by an unset instruction-size query, original G/H negative attempts and the zero-suppressed-statistics parser correction. The safe X86 PC-state size accessor replaced the failing observer query before all accepted runs. No failed result was silently relabeled as successful.

There are no remaining blockers to this Stage 1 scope. Precise exclusive byte-level wrong-path provenance remains unavailable for some requests; mixed/unknown classification, shared buffers, merges, unfinished consumers and unrelated squashes limit stronger claims. Secondary-cache accounting is established, but complete secondary-effect provenance is not. Multicore, complete security isolation, execution-domain implementation, final research benchmark selection and avoidable-cost counterfactuals remain outside this stage. The meaningful quantified eligible request-level provenance satisfies criterion 6; any subsequent claim requiring all-event exclusive wrong-path identity must be treated as unresolved.

Use `docs/STAGE1_README.md` for exact build, run, analysis, validation and reconstruction commands. `reports/STAGE1_STATUS.json` is the machine-readable acceptance record. `reports/STAGE1_DELIVERABLES.txt` inventories Stage 1 artifacts including local traces. Detailed methodology is in the nine Stage 1 documents; the original Stage 0 README, reports, source and raw results are unchanged. No Stage 2 isolation mechanism, new replacement policy or mitigation was implemented.
