# Observational instrumentation design

The reference simulator, Stage 0 outputs, configs and documentation remain untouched. `environment/stage1_reference_manifest.json` records hashes of all original tracked project files and the reference executable. A separate native-filesystem Git worktree contains modifications. Build logs, failed probes, patches, manifests and results have separate Stage 1 paths.

Runtime controls:

- `STAGE1_MODE=off` (or unset): no observer events, Request extensions or provenance maps are populated.
- `STAGE1_MODE=aggregate`: event counters and whole-run committed code-line footprint; no detailed request/ancestry map construction. Individual request IDs/provenance are unavailable in this mode.
- `STAGE1_MODE=trace`: aggregate counters plus ordered JSONL event records and detailed request/branch/consumer tracking.
- `STAGE1_PREFIX`: explicit output prefix, required when enabled. Output-open failure aborts the attempt rather than silently dropping evidence.

Counters are host-side observational counters, separate from gem5's architectural statistics. No simulated event is scheduled, no RNG is consumed, and no packet address, command, predictor entry, replacement timestamp or cache behavior is changed. The trace is lossless and compressed after simulator exit. Each event has a monotonically increasing event ID and tick. Exact architectural equivalence is tested rather than inferred from this design.

Changes span `base/stage1_trace.hh`, BPU, O3 fetch/IEW/commit, classic BaseCache/tag accounting, an LRU read accessor and a Python-only ROI marker binding. The checked-in Git patches are the authoritative modification record. No isolation mechanism, cache bypass or new replacement policy is implemented.

Branch records separate prediction, execution resolution, BPU correction, committed history and discarded history. Conditional predictor direction differs from the effective direction after BTB/target selection. Classification distinguishes conditional-direction, effective-direction/BTB, target-address and micro-PC/other errors. A target-address match cannot disprove an X86 micro-PC prediction error.

Cache hit/miss observations are inserted immediately next to native compatible counters. Tag touches are separate from these command-level outcomes. Fills are observed at `handleFill`; successful allocations distinguish invalid-way use and valid victim eviction after `handleEvictions` succeeds. Candidate events do not assert successful allocation. Cache invalidations retain unknown request provenance rather than borrowing an unrelated current request.

LRU metadata snapshots are existing timestamps before/after actual tag-store `touch/reset`. Equal timestamps are real model behavior; an independent shadow checker uses candidate-way order to resolve ties. Secondary-cache command and maintenance paths can differ from primary L1I demand reads and are not forced into identical accounting formulas.

The first enabled probe failed because an observer called the fatal-checked `StaticInst::size()` on an unset size. The correction reads X86 PC-state length and marks zero lengths ambiguous, without modifying decoding. The failed attempt remains in raw results. Patch anchor checks also rejected an overly broad textual match before compilation; the generator was narrowed to the exact function.

Rebuild from a clean worktree by applying the patch identified in `patches/stage1/current.json` to the pinned upstream commit, then running `scons build/X86/gem5.opt -j 4`. `prepare_stage1.sh` creates the separate worktree; `build_stage1.sh` captures compilation output. `instrument_stage1.py` is an alternative checked generator for instrumentation-owned files, not a command to run on an arbitrary user-modified tree.
