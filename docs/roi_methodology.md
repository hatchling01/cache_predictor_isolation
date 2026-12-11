# ROI and warm-up methodology

Directed programs execute initialization, a deterministic warm-up call, `m5_work_begin`, the measured kernel, `m5_work_end`, then termination/output. The native run skips pseudo-instructions but executes the same computational kernels and checksums. The X86 m5 opcode implementation comes from the pinned release's `util/m5/src/abi/x86/m5op.S` and headers.

The separate Stage 1 config sets `System.exit_on_work_items=True` only for marked runs. At workbegin it emits marker 0, dumps initialization/warm-up stats, resets counters, then emits marker 1. At workend it emits marker 2, dumps ROI stats, resets, then emits marker 3. A final dump contains termination. The instrumented Python marker binding logs these observer events in the exact host callback surrounding statistics reset; same-tick cache events are separated by event IDs rather than guessed tick inequalities.

`m5.stats.reset()` resets measurement counters, not cache contents, LRU timestamps or predictor state. No drain, flush or CPU replacement is inserted. Outstanding requests and predictions may cross ROI boundaries. The trace spans the whole run so attribution can be reconciled using outcomes outside the measured interval. ROI event counts select events strictly between markers 1 and 2; they do not discard a fill merely because its request originated in warm-up.

The initial, ROI and termination dumps remain separately labeled. Native hits/misses/replacements in the ROI dump are checked against the exact marker-bounded event interval. Retired consumer categories are final-outcome labels, not a restriction that every consumer retires within the ROI. Whole-run committed code-line footprint counts first sightings and must not be mistaken for an ROI working set.

Marker instructions and their serialization can influence timing at boundaries; this is part of the explicit measurement mechanism. ROI runs are not directly compared with marker-free whole-program counts as if they used identical populations. The whole-program equivalence experiments use the original Stage 0 config and binaries unchanged.
