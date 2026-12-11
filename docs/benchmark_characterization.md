# Preliminary application characterization

These are whole-program, single-core X86 O3 feasibility measurements, including static libc, initialization, algorithm execution, output and termination. They use aggregate instrumentation and seed 5489. MPKI is the relevant native count divided by retired instructions times 1000; IPC is retired instructions / cycles. Per-level replacement counts, raw denominators, commands and hashes are in `results/processed/stage1/summary.csv` and each run manifest.

| Workload | Retired instructions | Cycles | IPC | Branch MPKI | L1I MPKI | L1D MPKI | L2 MPKI | L1I valid evictions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| applications/dijkstra | 48924484 | 30006142 | 1.63048 | 1.13804 | 0.0232195 | 1.13863 | 0.0583348 | 433 |
| applications/patricia | 69555915 | 63951859 | 1.08763 | 6.50071 | 15.2438 | 0.951925 | 0.312439 | 1033368 |
| applications/qsort | 14949628 | 19448432 | 0.76868 | 6.65695 | 0.0773932 | 31.5293 | 5.5386 | 437 |

Source: MiBench public mirror https://github.com/embecosm/mibench, pinned revision `0f3cbcf6b3d589a2b0753cfb9289ddf40b6b9ed8`. Sparse retrieval and exact static GCC commands are preserved in the fetch/build scripts and `benchmarks/source/stage1/application_sources.json`. Upstream notices are preserved under `benchmarks/source/stage1/licenses/`; the Patricia notice is terse and should not be interpreted as a stronger licensing assurance. The original mirror is unchanged. A separate Patricia copy removes one unused obsolete RPC header, with a saved patch and original compile failure.

Native validation independently checked 10,000 descending qsort results, 20 Dijkstra shortest paths against a heap-based reference and path sums, and 10,440 Patricia membership results over 451 distinct keys including the default key. Simulator stdout and stderr match native execution byte for byte. Patricia unconditionally returns exit 1 upstream: that expected guest status is recorded explicitly, not hidden as a normal exit 0.

Whole-run distinct committed 64-byte virtual code lines are qsort 784 (49 KiB), Dijkstra 810 (50.625 KiB), and Patricia 1067 (66.6875 KiB). These are unique code footprints, not temporal working sets or simultaneous cache residency. Patricia has substantial observed instruction-cache pressure (1,060,298 L1I misses and 1,033,368 valid evictions) and merits later algorithm-ROI analysis. Qsort is dominated more by data misses and branch difficulty; Dijkstra provides a useful low-L1I-pressure comparison. Diversity and feasibility motivate retaining all three. No application trace provenance or speculative pollution causality is inferred from these aggregate runs. Runtime/library/IO effects and small inputs limit generalization; these are preliminary workloads, not final research results.
