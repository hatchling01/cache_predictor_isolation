# Controlled isolation methodology

Stage 2C uses the validated Stage 2B executable at simulator commit `030b98be3d6f436035be178e8b9b3072aca64250`; no simulator or kernel rebuild. Five conditional-direction modes retain the same BTB/RAS/indirect predictors, one X86 hardware thread, 3 GHz clock, 32 KiB L1I/L1D, 512 KiB L2 and LRU policies. This is a cooperative two-process mechanism experiment, not a general security or real-application result.

## Work and matching

`benchmarks/source/stage2c/controlled.c` forks two CPU-0-pinned processes, registers both before warm-up, alternates through blocking pipes, and verifies separately computed outputs. Each configuration restores the **same payload-ready architectural checkpoint** for a condition/interval/input/warm-up point. O3 and predictor state are cold; the KVM preparation has never activated the banked predictor. Fixed warm-up executes with an independent state copy; measured state starts from its original seed. Cache warm-up remains workload-dependent and is measured rather than assumed complete.

A derived loader checkpoint removes only orphaned processes from the old embedded continuation and accepts a new readfile payload. This was necessary because restoring the original checkpoint resumes its saved old `/tmp/stage2a` script. The loader and every point have logs and file-hash manifests. Base resources and the original checkpoint remain untouched. Both registered address spaces remain alive until gem5 stops: A exports ftrace directly using `m5_write_file`, while B blocks. This avoids post-exit CR3 reuse during shell export. Registration still requires the existing trusted OS cooperation, nopti/nokaslr and no address-space reuse.

| Condition | Construction | Total units/process | Interval units | Warm-up units/process |
|---|---|---:|---|---:|
| A | Eight predictable same-outcome branches | 2,048 | 32 / 256 / 2,048 | 256 |
| B | Eight shared-PC, domain-opposed branches | 2,048 | 32 / 256 / 2,048 | 256 |
| C | 32 unrolled LFSR branches; measured recurrence period 8,191 | 1,024 | 2 / 32 / 512 | 256 |
| D | 1,024 branches in 64-byte blocks; 65,540-byte function | 64 | 1 / 8 / 64 | 1 |

These are useful-work units, **not retired-instruction requests**. Measured retired user instructions per turn are exported. A/B full and half local-history tables have eight distinct indices, with exact cross-domain collisions. D exceeds L1I capacity but also aliases heavily in local-history and BTB indexing; it tests combined pressure, not an isolated instruction-footprint cause. Exact PCs, disassembly and index counts are preserved. C stresses history geometry; intended capacity pressure is accepted only to the extent supported by measured contrasts.

The primary design is 60 runs (4 conditions x 3 intervals x 5 modes), reusing six pilot runs. Five reversed-polarity B runs at interval 256 test input sensitivity. One B/P0M replay tests deterministic reproducibility, not independent statistical uncertainty. Four smaller selected traces examine B/P0M versus B/P3 direction interference and D/P0M versus D/P1 speculative cache effects. Selected traces are mechanism evidence and are excluded from primary cost comparisons.

## Measurement intervals

Work markers delimit registration (100/101), warm-up (300/301), per-turn computation (200/201), four nested first/last-turn windows (500..503/510..513), and final synchronization fence (900). Independent guest ftrace records scheduled PIDs and ordered turn markers. The 900 fence occurs after both outputs and the final handshake, before evidence export.

* **ROI:** sum of disjoint computation-marker intervals, including loop/marker overhead and any kernel interrupts within them. Cache counts here are system-wide interval counters.
* **Main:** first computation begin through last computation end, including switching, kernel and synchronization work. Elapsed cycles use ticks / configured clock period; O3 native cycles are exported separately.
* **End-to-end:** O3 activation through marker 900, including process initialization, registration, warm-up and final synchronization, excluding evidence export.
* **Whole O3:** native final statistics and aggregate provenance, including export. These must not be presented as main-ROI or process-specific counters.

Native `mispredicted::DirectCond` is a conditional-control error, including target/BTB effects; it is not a direction-only counter. Selected event joins compare saved predicted direction against resolved direction and report executed and committed subsets by original owner. Taken-target-address errors are reported separately with their exact definition. Native corrected-history counts are not substituted for branch recovery events. Whole-O3 recovery events come from the existing provenance counter. Unavailable interval counters are null with explanations, never inferred zeros.

Cache formula vectors use gem5's `VectorInfo.result`; all six final access/miss snapshot totals must equal the native final dump. Cache misses and MPKI use the denominator for the stated interval. Aggregate valid evictions, invalid allocations and metadata touches/resets retain their whole-O3 scope.

## Recovery and provenance limits

Nested windows report actual retired user instructions and exact useful units, and are tied to independently corroborated turns. With intervals below four units, some windows are empty marker calibrations and are excluded from learning claims. These are **post-marker windows**, not precisely the first retired instructions after a P1 reset: predictor activation precedes the guest ftrace/ROI marker, and user glue can execute in between. Native snapshots also lack per-owner direction counters. Exact reset-aligned recovery time therefore remains unresolved without an online reset event carrying domain, generation, prediction sequence and retired-user-instruction count, plus matching per-owner direction and cache window deltas. No rebuilding is justified solely to hide this limitation; the request explicitly permits reporting it.

Selected full-system traces retain the Stage 1 event ordering, aggregate reconciliation, request ancestry, mapped-uop partition, MSHR and timestamp-LRU checks. Only cache actor prefixes are adapted for the board configuration. Wrong-associated requests use existing classification; speculative alone does not mean wrong-associated. Conservative after-squash examples require a matching fetch ancestry boundary and exclude merged or unknown origins. Logical-request association is not a marginal causal cache or cycle cost.

P1 reset events are reconstructed from actual prediction-owner transitions, ignoring K/U as the production algorithm does, and checked against the native reset counter. The older 14-reset/11-direct-switch observation lacks a P1 event ledger; task-scheduling projection and the older baseline post-exit trace are retained as qualifications, not invented explanations for every reset.

## Cost and reproduction

`aggregate.py` exports absolute and normalized matched differences for P0M-P0, P1-P0M, P2-P0M, P3-P0M and P2-P3 for all three cost intervals. It requires equal outputs and the same point checkpoint across all modes. Differences are measured contrasts, not additive causal decomposition; no nominal misprediction penalty is multiplied into measured cycles.

Use `scripts/run/run_stage2c.sh PLAN.json` in WSL with existing KVM access. It refuses existing run labels, verifies the executable and guest binary hashes, and runs sequentially. Preparation via `--root-kvm` only grants the existing KVM group before dropping to the project user. Do not run the full plans over existing outputs; generate a plan of unstarted labels to resume. `analyze.py LABEL`, `trace_analysis.py LABEL`, and `aggregate.py --refresh` operate on preserved evidence without simulation. Trace FIFOs stream into lossless gzip archives with raw and compressed hashes and round-trip verification. Host timing includes streaming compression; postprocessing is recorded separately. Peak RSS and local artifact bytes are exported. Guest-only compilation time was not separately measured.

Raw failures and calibrations are retained separately from validated primary runs. See `reports/STAGE2C_REPORT.md`, `reports/STAGE2C_STATUS.json`, and `results/processed/stage2c/` for actual completion, numerical evidence and limitations. No replacement-policy modification, mitigation or Stage 2D experiment is included.
