# Stage 2B.2: PASS within the cooperative ownership scope

Implemented P0, P0M, P1, P2 and P3 conditional-direction configurations. All five compiled in one coordinated incremental build, restored the same checkpoint once each, and independently passed guest-output, scheduler/registration, routing, configuration and instrumentation checks. This is functional verification, not performance characterization.

## Implementation

P0 uses the legacy Tournament operations. P0M shares a full user bank between A/B; P1 resets that temporal user bank on protected-user changes. P2 supplies two half-entry user banks and P3 two full banks. P0M/P1/P2/P3 each have identical separate full kernel and unknown banks. Two-bit counters, zero initialization, instShiftAmt=0 and zero prediction latency are preserved.

Ownership classification/registration is independent of logging. BAC captures before lookup; const BPU Owner and const banked History owner/bank/generation survive speculative updates, training, correction and squash. Unconditional branches use their captured owner in the global-history path. The terminal observer side table is not consulted after erasure. Hardware ThreadID, BTB, RAS and indirect algorithms are unchanged. Unknown/ambiguous predictions use U and never protected banks outside original P0's intentionally shared baseline.

P1 distinguishes first activation from reset and ignores intervening K/U activity when tracking the last protected user. Reset clears all user counters and histories and increments its generation. Stale speculate/recovery cannot modify the new state; stale terminal operations release their histories. No cache flush, added serialization, modeled physical reset latency, kernel rebuild, download or new simulator worktree was introduced.

## Component verification

| Checks against production implementation | Actual result |
| --- | --- |
| Sparse independent reference: indexing, conditional/unconditional histories, choice/local/global training and correction | PASS: 640 events per mode, 3,200 total; decisions and full logical-state hashes checked |
| Direct counter saturation, P2 geometry and boundary/index assertions | PASS |
| P0M shared-user interference | PASS: B activity changes held-fixed A's next decision from 0 to 1 |
| P2/P3 fixed-A/varying-B noninterference | PASS: identical A decisions and logical-state trajectories for B activity 0, 1 and 7 |
| P1 complete reset and stale speculate/recover/commit/squash rejection | PASS; forced stale operations leave the new bank unchanged and release terminal histories |
| Nested reverse squash, outstanding original-bank recovery/commit, private retention and K/U separation | PASS |
| Lifetime closure and functional ownership with logging disabled | PASS |

Final production-core suite: **3,399 counted assertions**, plus driver lifetime checks; 2.477 host seconds, 18,176 KiB Python peak RSS and 127,236 KiB largest-child peak RSS. Logging-enabled and disabled classifier checks passed; their separate compile/run costs are retained in logs. These peaks are separate processes, not a concurrent sum. Intermediate checks and the corrected pre-build failure remain preserved.

## Full-system integration

| Mode | Result | Body user instructions | Body cycles | Resets / stale FS operations | Private reentry checks | Host s | Peak RSS KiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| P0 | PASS | 4600 | 5273 | 0 / 0 | 0 | 97.479 | 17,033,216 |
| P0M | PASS | 4600 | 5353 | 0 / 0 | 0 | 95.434 | 17,032,960 |
| P1 | PASS | 4600 | 6744 | 14 / 0 | 0 | 95.457 | 17,033,472 |
| P2 | PASS | 4600 | 5478 | 0 / 0 | 13 | 96.479 | 17,033,472 |
| P3 | PASS | 4600 | 5526 | 0 / 0 | 13 | 96.289 | 17,033,472 |

Every case completed the expected twelve turns and independently matched every arithmetic output, including final A=588 and B=15295377651975089524. Each run corroborated its twelve online registrations against its own guest scheduler evidence (51 scheduler switches, 11 direct A/B switches). All configurations are cold predictor initializations over the same restored architectural state; no warm predictor checkpoint is claimed.

P0 matches **43,184 non-host marker counters with zero differences** against Stage 2B.1, and its complete Stage 1 aggregate accounting JSON is identical. P0M/P1/P2/P3 are intentionally not required to match speculative events, cycles or cache statistics. Their Stage 1 accounting agrees with the per-owner predictor lifecycle totals. Every cache-hierarchy configuration section exactly matches the reference, including LRU; source changes do not touch cache operations. Body cycles are correctness-run observations, not comparative performance conclusions.

| Mode | Predictions | Unknown | PC/privilege ambiguities | Known coverage | Independent registrations | Routing violations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| P0 | 4,390,866 | 174,916 | 8,090 | 96.016367% | 12 | 0 |
| P0M | 4,387,974 | 176,800 | 10,094 | 95.970806% | 12 | 0 |
| P1 | 4,389,969 | 176,718 | 10,106 | 95.974505% | 12 | 0 |
| P2 | 4,388,641 | 176,804 | 10,099 | 95.971327% | 12 | 0 |
| P3 | 4,388,564 | 176,813 | 10,098 | 95.971051% | 12 | 0 |

P1: one initial activation, **14 resets**, generation 14 and **831,670 reset bits** in aggregate. This counts prediction-domain transitions across all user glue as well as the marked bodies; it is not a count of the eleven direct scheduler switches. FS stale-generation counts are zero; the adversarial component test, not these serializing OS switches, demonstrates rejection. P2/P3 each verified 13 unchanged private-bank reentries. Banked histories allocated minus released equals five pending at final exit and matches the observer; these five are censored, not silently completed. P0's unused audit Core has no live banked histories; its observer likewise reports five pending records.

## Exact logical storage

| Mode | User/shared bits | Kernel bits | Unknown bits | Persistent control bits | Persistent total bits |
| --- | ---: | ---: | ---: | ---: | ---: |
| P0 | 59,405 | 0 | 0 | 0 | 59,405 |
| P0M | 59,405 | 59,405 | 59,405 | 130 | 178,345 |
| P1 | 59,405 | 59,405 | 59,405 | 196 | 178,411 |
| P2 | 57,368 | 59,405 | 59,405 | 130 | 176,308 |
| P3 | 118,810 | 59,405 | 59,405 | 130 | 237,750 |

Full bank: 59,405 bits. Half bank: 28,684 bits. P0's single all-domain bank is counted once. P2 matches P0M's user table-entry budget, but uses 2,037 fewer logical bits due to narrower histories; exact bit-capacity equivalence is not claimed. P1 bank control is 2-bit none/A/B identity plus a 64-bit generation. Each non-P0 mode also includes 130 common functional registry bits (two fixed A/B slots, each 64-bit raw CR3 plus validity; labels implicit), included in the table control/total columns. P0 classification is audit-only. Add saved routing tags separately per live banked history: 4 bits for owner/bank, or 68 bits in P1 including its saved generation. Existing recovery snapshots are separate. These are logical encodings, not C++ object sizes, physical SRAM packing, area or reset circuitry. Diagnostic maps/counters/hashes, dormant legacy allocations in banked modes and P0's unused audit bank are simulator bookkeeping. See storage.json and the architecture document for formulas and exclusions.

## Costs, provenance and limitations

One incremental SCons build: **239.499 host seconds**, reported peak RSS **8,602,460 KiB**. Five sequential restores: **481.139 host seconds total**, maximum peak RSS **17,033,472 KiB**. Per-run analysis takes about 0.2 seconds (P0 0.319 seconds); exact time/memory and commands are logged. No detailed branch trace was generated. Earlier successful intermediate component invocations, setup and source-edit time are not included in the final component timing above.

Simulator branch stage2b-isolation in the reused gem5-stage2b worktree: commit 030b98be3d6f436035be178e8b9b3072aca64250. Executable SHA256: 69237a19bdca8e1cec598bbee9823043d229746f410372b1d860a48c7cef9292. The validated observer executable was copied and hash-verified before rebuilding; its native preservation path is in preserved_observer.json. Original Stage 0/1 simulator worktrees and Stage 2A artifacts were not modified. Source edit assertion stops and a component formatting warning were corrected before the one gem5 build; no failed or repeated FS simulation occurred.

Scope remains trusted cooperative registration, X86, one coupled thread/core, nopti/nokaslr and no task/address reuse. Unsupported frontend capture, multiple contexts, invalid domain/mode and different pinned predictor geometry are rejected. No support is claimed for exec, KPTI, shared-mm tasks, multicore, arbitrary kernels or changed frontend configurations. No complete predictor isolation, timing noninterference, Spectre immunity or representative performance claim is made.

Deliverables: docs/predictor_isolation_architectures.md; docs/execution_domain_ownership.md; patches/stage2b/isolation/ and isolation_core.hh; tests/stage2b/test_isolation.py and isolation_driver.cc; scripts/run/stage2b_isolation.py and run_stage2b.sh; scripts/analysis/validate_isolation.py and isolation_storage.py; results/raw/stage2b/isolation/; results/processed/stage2b/isolation/; logs/stage2b/isolation/. Final integrity checks verify 65 new run-output hashes and the affected source/binary/header artifacts. Raw statistics, aggregate ownership/bank evidence, manifests and failures are retained.

Stage 2B.2 is complete within this scope. No performance sweep, application combination, alternative replacement policy or Stage 2C work was performed. Stop and await instructions.
