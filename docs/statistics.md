# Stage 0 statistics semantics and validation

The authoritative values are each run's raw `stats.txt`. `parse_stats.py` parses complete dumps, preserves exact integer values, rejects duplicate counters/truncated dumps and represents non-finite ratios as JSON null. `summarize_stage0.py` checks every required source key against the actual dump, saves the source names, exports all counters in CSV/JSON, and computes derived metrics. It fails on missing required counters rather than substituting zero. Tests use fabricated parser fixtures strictly as software test inputs, never as simulator observations.

| Metric | Direct source / derivation | Interpretation |
|---|---|---|
| Cycles | `system.cpu.numCycles` | Simulated CPU cycles, not host runtime. |
| Retired instructions | `simInsts` | Whole-system architectural instructions; this baseline has one core and one workload. Includes libc and initialization. |
| IPC / CPI | `simInsts / system.cpu.numCycles`, reciprocal | Cross-checked to 1e-6 against `system.cpu.ipc` and `.cpi`. Architectural instructions, not X86 micro-ops. |
| Committed branches | `system.cpu.branchPred.committed_0::total` | BPU histories actually committed on thread 0; excludes branch histories ultimately squashed. |
| Committed conditional branches | sum of actual `system.cpu.branchPred.committed_0::DirectCond` and `...::IndirectCond` entries | Hardware thread 0, typed branch categories. These are distinct from speculative lookups. |
| Conditional predictions | `system.cpu.branchPred.condPredicted` | Includes speculative prediction requests; not a retired conditional-branch count. |
| Branch mispredictions | `system.cpu.branchPred.mispredicted_0::total` | Committed branches whose prediction was wrong, including target/BTB effects; do not confuse with possibly-squashed corrections. |
| Branch MPKI | `1000 * branch_mispredictions / simInsts` | All committed branch types, not conditional-only direction errors. |
| Cache accesses / hits / misses | `{cache}.overallAccesses::total`, `.overallHits::total`, `.overallMisses::total` | `{cache}` is `system.cpu.icache`, `system.cpu.dcache`, or `system.l2`. These are overall cache request counters, not necessarily unique dynamic instructions or off-chip transactions. MSHR merging and write traffic matter. Each run checks hits + misses = accesses. |
| Cache MPKI | `1000 * overallMisses::total / simInsts` per level | L2 is unified. It is not an instruction-only L2 metric. |
| Replacements | `{cache}.replacements` | `BaseCache::handleEvictions` increments for a valid victim replacement. Does not count cold allocation into invalid entries as a replacement, and does not count every metadata touch. In the uncompressed baseline each replacement victim is a cache block. |
| Fetch activity | actual `system.cpu.fetch.*` and per-thread fetch counters exported with source names | Fetch lines, fetched instructions/branches, status cycles and other counters reflect pipeline activity, including speculative work. Squashed fetched micro-ops cannot be directly converted into speculative-fill counts. |
| Memory stalls / latency | cache `.blockedCycles` categories, per-thread I-cache stall counters, memory-controller queue/latency counters when emitted | Exported in `memory_fetch_auxiliary_counters` with exact names. These are diagnostics, not a single exclusive memory-stall-cycle decomposition. Do not sum overlapping counters or convert ticks to cycles without the recorded clock. |
| Host measurements | `hostSeconds`, other `host*` counters, separate `host_time.txt` | Wallclock, simulation rate and host memory consumption. Excluded from architectural reproducibility comparison. |

Test A has no O3 BPU and therefore no branch-predictor values in the summary; these are null/N/A, not invented zeros. Optional zero-event statistics can be absent due to gem5 prerequisites/nozero flags; the summary preserves null for unavailable optional entries and never infers an event count solely from absence. Complete raw stats are retained.

## Release-specific counter traps

In `src/cpu/pred/bpred_unit.cc`, `BPredUnit::commitBranch` increments `condIncorrect` inside the general `hist->mispredict` block without a conditional-branch guard. Its name alone is therefore insufficient to interpret it as conditional-only incorrect predictions. The typed `committed` and `mispredicted` arrays are used instead. `corrected` counts out-of-order corrections which may later be squashed by an older branch; it is not the committed misprediction count. `condPredicted` counts speculative predictions.

`system.cpu.fetch.icacheSquashes`, when emitted, counts stale outstanding I-cache completions discarded by the CPU. A response can have filled a cache before being discarded; a response received before squash will not be counted there even if its instruction is eventually wrong-path. A translation can instead be squashed before issuing a cache request. Therefore this statistic neither isolates nor exhaustively counts wrong-path fills.

## Attribution requiring later instrumentation

Existing aggregate counters do not directly distinguish all correct/wrong-path fetch requests, speculative cache fills, or replacement-state changes attributable to eventual branch ancestry or a security domain. `INST_FETCH`, requestor/context/task IDs, prefetch labels and squashed instructions are different classifications. Precise attribution needs dynamic request/branch/domain tracking across issue, merging, fill, hit-touch, eviction, squash and commit. No such simulator modifications were made in Stage 0.

## Runtime warnings and interpretation

The raw console logs are part of the result, including any gem5 warnings about syscall handlers, statistics or startup. Validation requires correct native-matched output and normal termination, but cannot establish that ignored Linux setup calls are harmless for arbitrary real applications. No full-system scheduling or domain-isolation experiment is claimed. See `simulation_limitations.md` and the final report for actual warnings encountered.

Actual final-run warnings were reviewed:

- `set_robust_list`, `rseq` and `mprotect` are ignored by SE handlers. These single-threaded tests match native outputs despite those warnings. Robust mutex/rseq behavior and memory protection are not validated; ignoring mprotect is particularly incompatible with treating these SE runs as a security isolation model.
- `/proc/self/exe` readlink returns the configured benchmark binary path. All repeats use the same path; applications relying on more complex procfs semantics require separate checks.
- O3 histogram bucket widths do not evenly divide two requested ranges; gem5 rounds histogram bins up. Exported histogram entries are preserved, but no exact-bin interpretation is used in the acceptance checks or plots.
- A legacy-statistics deprecation warning identifies counters outside a statistics Group. Parsing and architectural comparisons succeed; no warning was suppressed.
- Sockets/listeners are disabled in noninteractive execution. No debugger was required.
- `pydot` is not installed in gem5's embedded Python search path, so optional DOT/PDF configuration diagrams are not generated. Actual config.ini/config.json are present and checked; the requested plots are generated independently using Matplotlib. Installing a system-wide graphical dependency is unnecessary for these deliverables.

The actual build-info manifest reports optional HDF5 and PNG features disabled in the selected default X86 build, despite installed development libraries. Text statistics and CSV/JSON export are verified. Protobuf, Zstandard and SystemC support are reported enabled. No HDF5 output or PNG framebuffer capability is claimed. Capstone and Valgrind support are also absent; GNU objdump verifies workload branches.

Observed auxiliary counter examples for C_branch: `system.cpu.fetchStats0.icacheStallCycles=582944`, `system.cpu.dcache.blockedCycles::no_mshrs=119`, `system.cpu.icache.blockedCycles::no_mshrs=390`, and `system.mem_ctrl.dram.avgMemAccLat=24616.19` simulator ticks. These values have different scopes and units and are not summed. `system.cpu.fetch.icacheSquashes=12876` exceeds the L1I miss count (885), reinforcing that stale fetch completions must not be interpreted as a count of wrong-path cache misses.
