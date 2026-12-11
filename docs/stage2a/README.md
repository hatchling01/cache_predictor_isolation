# Stage 2A — full-system Linux execution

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
