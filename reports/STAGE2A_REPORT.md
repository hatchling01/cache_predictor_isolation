# Stage 2A report

**PASS: full-system execution-domain feasibility established.** All eight criteria pass. No gem5 source changes, new simulator builds, predictor isolation, replacement-policy changes, application combinations or Stage 2B work were performed. The validated Stage 1 executable is reused without modification. See `STAGE2A_STATUS.json` for explicit scope and limitations.

## Validation results

1. PASS — 570 prior tracked files, two executables, sixteen Stage 1 trace archives and both clean source trees verified unchanged.
2. PASS — Official Linux 5.4.49 / Ubuntu 18.04 image boots and guest shell commands complete under the existing executable.
3. PASS — O3 take-over, one core, TournamentBP, 32/32/512 KiB, eight ways, 64-byte lines and LRU verified in generated configuration and native counters.
4. PASS — Two fork-created guest processes (PIDs 1136 and 1137), CPU affinity zero, twelve deterministic turns, 12 independently correlated scheduler markers.
5. PASS — PID/address-space/kernel semantics documented; actual CR3 write observed; hardware ThreadID and ExecAsid explicitly rejected as process identifiers.
6. PASS — 24 ordered guest work markers and native retired-user counters checked; twelve bodies retire 4600 user instructions in 5273 cycles.
7. PASS — Boot plus two restored runs reproduce all marker counters; two comparisons of 43184 non-host counters each have zero differences.
8. PASS — Download, boot, checkpoint, restore, O3, memory, instrumentation and bounded trace costs measured and recorded separately from extrapolations.

Guest domain A is PID 1136 and B is PID 1137, with distinct address spaces created by `fork()`; B's parent is A. Both run on CPU 0, named `s2a-A/B`. Blocking pipes enforce A0,B0,...,A5,B5. Independent Python arithmetic validates every cumulative output: final A=588 and B=15295377651975089524. Linux ftrace validates the current scheduled PID at every guest trace marker; it records 51 switches overall and 11 direct switches between these PIDs. These are real guest scheduler events, rather than changes to gem5 hardware thread IDs. All 24 workbegin/workend markers occur in the expected order. The twelve bodies retire exactly 4600 user instructions and 5273 O3 cycles in every accepted run. Per-body counts are in `results/processed/stage2a/validation.json`; inter-marker transition gaps include kernel work and user-side synchronization, and are not labeled pure context-switch overhead.

The two restored runs reproduce the booted run exactly on 43,184 non-host counter comparisons each, with zero differences. Host-dependent counters are excluded. This includes instruction/cycle/cache behavior at all ROI markers. Reproducibility is conditional on the pinned checkpoint, kernel, disk, configuration, workload, seed and CPU path. It demonstrates repeatable cold-start/prefix warm-up, not saved predictor or resident-cache state.

## Measured costs

| Run | Total host s | O3 host s | Peak RSS KiB | Body user instructions | Body cycles |
| --- | --- | --- | --- | --- | --- |
| boot_kvm_apic | 93.849 | 58.792 | 381184 | 4600 | 5273 |
| restore_off_v2 | 90.671 | 55.412 | 17032960 | 4600 | 5273 |
| restore_targeted | 245.069 | 210.686 | 17033728 | 4600 | 5273 |

Resource downloads total 714,677,603 bytes: disk gzip 688,119,691 and kernel 26,557,912. Unpacked disk is 2,147,483,648 bytes. Fetch, unpack and checksum work took 142.591 s combined. Boot reached the guest checkpoint exit in 6.449 s including instantiation (5.909 s after instantiation); checkpoint creation took 28.121 s and stores 62,036,139 bytes. Restored instantiation took 34.433 s. The original DDR4_2400_16x4 one-rank 16 GiB geometry is retained, but Linux sees only 512 MiB via `mem=512M`; the high restored RSS reflects serialization of the entire backing range.

Aggregate O3 execution retired 11,816,021 instructions in 58.792 host s (200,979.1 instructions/s), including setup, synchronization, kernel, ftrace and serial-console collection. Aggregate/off ratio is 1.0610 in one trial, not a statistically established overhead estimate. Boot instruction rate is unavailable with KVM `usePerf=False`; its zero counters are not used as measurements. A preceding Atomic trial measured 1,639,828 instructions/s at a 101.40 s snapshot (166,283,412 instructions, 0.100218 simulated s), and was stopped after 165.276 host s to use verified KVM acceleration.

The targeted first A-to-B handoff trace stores 94,243,574 raw bytes, compressed losslessly to 11,906,643; its bounded interval took 153.050 host s. It contains a CR3 write to `0x19f44000` at tick 2867253202674, commit sequence 3287358, kernel PC `0xffffffff8104253c` (`load_new_mm_cr3`, mapped with `addr2line`). ExecAsid remains zero: the generic X86 implementation does not provide a useful process ASID. This single trace supports the address-space transition, not a complete CR3/PID mapping. Exact records and hashes are in `targeted_trace.json` and the raw gzip archive.

At the measured aggregate rate, extrapolated times are 49.8 s for ten million instructions, 497.6 s for one hundred million, and 82.9 min for one billion. These are arithmetic estimates, not measured workload durations. Use one reusable post-boot checkpoint, serial restores to stay within host RAM, a controlled O3 warm-up prefix, aggregate measurements and only narrowly bounded traces for Stages 2B–2D. Avoid verbose console collection in later timed regions. Capacity changes require a separately documented baseline.

## Failures and resolved issues

All six other attempts remain under `results/raw/stage2a`: an initial invalid Python `None` prefetcher (fixed to SimObject `NULL`); a 16 GiB exposed-memory Atomic initialization trial stopped at 102.626 s; the reduced-memory Atomic cost trial; two KVM trials with `nosmp` that disabled I/O APIC setup and stalled at IDE probing; and the first restore, which asserted `Fetch::startupStage priorityList.empty()` when switching before pending startup callbacks. Calling `m5.simulate(0)` after restore and before take-over fixes startup ordering without a source change. One interrupted KVM trial ended with signal 11; the restore assertion ended with signal 6. These are failed attempts, not accepted samples. WSL core-capture handling increased failure cleanup time; later runs restrict their process core dump settings. A nested inline source-reading command also failed shell quoting and was replaced with file-based analysis. `logs/stage2a/INCIDENTS.md` lists these distinctions.

KVM exists but was inaccessible to the user's ordinary groups. A root launcher adds the device group only to its process group list, drops to UID 1000 before gem5, and makes no persistent account/device changes. `usePerf=False` avoids unavailable perf counters. A single event queue with `sim_quantum=0` avoids the library's parallel-KVM quantum adding one millisecond to classic ROI exit events. Removing `nosmp`, while retaining one configured core and `maxcpus=1`, restored normal APIC/IDE boot. No packages, kernels, disks or simulator binaries were compiled for these fixes.

## Domain semantics, limitations and next-stage recommendation

Use **actual full-system Linux scheduling**, with PID/task identity primary and address-space identity tracked separately. Reserve a distinct kernel owner for future predictor work; do not assign all kernel branches to the last user process. Kernel threads may borrow an address space; threads may share one; KPTI can introduce extra CR3 writes. This experiment disables KPTI and KASLR for validation, and does not claim arbitrary Linux configurations are already supported. Ftrace supplies scheduler order; its guest clock is not assumed identical to gem5 ticks, particularly across KVM/O3 TSC calibration changes. Native gem5 ticks/cycles are used for CPU measurements.

The framework currently identifies the scheduled test process at guest markers and bounded trace events. Automatic fetch-time ownership of every branch, full PID/CR3 mapping, exact per-switch user-instruction boundaries and enumeration of all outstanding speculation/cache requests at FS switches remain future instrumentation work. They are not approximated from ThreadID, ASID zero or branch PC alone. Stage 1 established that speculative requests can outlive squash; future ownership must be snapshotted on prediction/request creation and survive kernel entry, scheduling and delayed completion. `docs/execution_domain_semantics.md` identifies precise existing source hooks. No explicit modeled-transition substitute was needed because real full-system operation is validated.

## Reproduction and preserved artifacts

Use `docs/full_system_setup.md` for actual commands and resource URLs. Essential artifacts: this report/status, the two requested documents, `configs/experiments/stage2a/full_system.py`, `benchmarks/source/stage2a/alternating.c`, run/setup/analysis scripts, all raw run manifests/configurations/statistics/guest consoles, `results/processed/stage2a/validation.json`, `computational_costs.json`, `targeted_trace.json`, and `checkpoint_inventory.json`. Large resources/checkpoint stay in native WSL paths identified by inventories; the 11.91 MB lossless targeted trace is preserved in project raw results. No `patches/stage2a` directory is needed because source was unchanged. Previous 570 tracked artifacts, two binaries, sixteen old trace archives and both pinned source trees were hash/status verified. Changes are committed locally only.
