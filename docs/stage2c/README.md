# Stage 2C — aggregate characterization complete

## Key Findings, Insights and Implications

* The 66 accepted aggregate cases establish four controlled regimes, not one universal isolation penalty.
* A's interval sensitivity differs from C's persistent geometry cost; requested units are not retired instruction counts.
* B's modest private-state ROI gains coexist with higher middle-interval main costs under both tested polarities.
* D combines pressure and frontend aliasing; detailed FS attribution and exact reset-aligned recovery remain unresolved.


**Detailed full-system speculative provenance and exact reset-aligned recovery remain unresolved.** 60 primary cases (four conditions × three intervals × five modes), five reversed-polarity B cases and one deterministic repeat: 66 validated simulations, 13 complete five-mode points, 195 matched contrasts. Planned selected detailed traces were not executed; Stage 1 SE evidence does not replace them.

A derived loader accepts a new payload instead of resuming the old fixed continuation. Each condition/interval/input uses one payload-ready KVM checkpoint, identical across modes, with cold O3 predictor/cache state and fixed warm-up. Both processes register before warm-up and remain alive during direct evidence export. Measured arithmetic resets independently of warm-up. Blocking pipes alternate actual guest processes; ftrace corroborates scheduling.

| Condition | Branch construction | Units/process | Intervals | Warm-up |
|---|---|---:|---|---:|
| A | Eight same-outcome branches, 100 bytes | 2,048 | 32 / 256 / 2,048 | 256 |
| B | Eight shared-PC opposing outcomes, 108 bytes | 2,048 | 32 / 256 / 2,048 | 256 |
| C | 32 LFSR branches, 1,813 bytes, period 8,191 | 1,024 | 2 / 32 / 512 | 256 |
| D | 1,024 branches/64-byte blocks, 65,540 bytes | 64 | 1 / 8 / 64 | 1 |

Exact cross-domain local-history PC indices collide. D also aliases within domains: 64 BTB indices, 32 full-bank local-history indices and 16 half-bank indices. It is combined cache/frontend pressure, not a footprint-only experiment. Global indices depend on history, not PC XOR.

## Actual measured turn instructions and ROI cycles

| Condition | Units/turn | Median user instructions P0M | P0 cycles | P0M | P1 | P2 | P3 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | 32 | 1,065 | 82,498 | 82,554 | 86,773 | 82,761 | 82,735 |
| A | 256 | 8,233 | 68,661 | 68,626 | 69,150 | 68,718 | 68,712 |
| A | 2048 | 65,709 | 66,541 | 66,506 | 66,577 | 66,539 | 66,517 |
| B | 32 | 1,261 | 91,977 | 91,250 | 91,974 | 90,580 | 90,564 |
| B | 256 | 9,325 | 75,484 | 75,323 | 75,306 | 75,089 | 75,095 |
| B | 2048 | 73,902 | 197,759 | 200,000 | 200,064 | 199,823 | 199,960 |
| C | 2 | 1,057 | 1,096,405 | 1,085,759 | 1,194,096 | 1,239,791 | 1,212,185 |
| C | 32 | 16,304 | 865,601 | 870,168 | 986,029 | 1,016,690 | 985,066 |
| C | 512 | 260,272 | 949,602 | 960,301 | 1,118,030 | 1,079,307 | 1,048,507 |
| D | 1 | 10,862 | 2,898,000 | 2,897,957 | 2,895,694 | 2,897,960 | 2,897,958 |
| D | 8 | 86,189 | 2,749,587 | 2,748,745 | 2,748,710 | 2,748,711 | 2,748,724 |
| D | 64 | 688,814 | 2,719,210 | 2,719,567 | 2,719,559 | 2,719,543 | 2,719,541 |

Requested units are not instructions. Fixed completed arithmetic work does not remove loop/marker overhead. First/last nested windows add instrumentation. ROI sums disjoint marked computation including any kernel interruption; main spans first begin to last end including switching; end-to-end adds initialization, registration, warm-up and final handshake, excluding export.

## ROI relative cycle differences against P0M

| Condition | Interval | P0 | P1 | P2 | P3 |
| --- | --- | --- | --- | --- | --- |
| A | 32 | -0.0678% | +5.1106% | +0.2507% | +0.2193% |
| A | 256 | +0.0510% | +0.7636% | +0.1341% | +0.1253% |
| A | 2048 | +0.0526% | +0.1068% | +0.0496% | +0.0165% |
| B | 32 | +0.7967% | +0.7934% | -0.7342% | -0.7518% |
| B | 256 | +0.2137% | -0.0226% | -0.3107% | -0.3027% |
| B | 2048 | -1.1205% | +0.0320% | -0.0885% | -0.0200% |
| C | 2 | +0.9805% | +9.9780% | +14.1866% | +11.6440% |
| C | 32 | -0.5248% | +13.3148% | +16.8384% | +13.2041% |
| C | 512 | -1.1141% | +16.4250% | +12.3926% | +9.1852% |
| D | 1 | +0.0015% | -0.0781% | +0.0001% | +0.0000% |
| D | 8 | +0.0306% | -0.0013% | -0.0012% | -0.0008% |
| D | 64 | -0.0131% | -0.0003% | -0.0009% | -0.0010% |

Four observed regimes: A exposes reset/relearning and switching under low intended interference; B's shared opposing patterns show aggregate control-error sharing sensitivity, without direction-only FS confirmation; C exposes reduced history/geometry cost; D combines high instruction miss pressure and frontend aliases. P2 can outperform P3 on some finite patterns: narrower history changes aliasing/learning, so capacity alone is not the mechanism. Preserve null and nonmonotonic outcomes.

B long P0M includes 24,586 kernel instructions and 1,231 L1I misses inside B's ROI versus no kernel instructions in medium turns. This interruption cannot be called pure predictor-learning cost. Four nonempty first/last-turn subwindows measure post-marker trajectories, not first instructions after a reset; empty windows are calibration only. Missing instrumentation is reset domain/generation/sequence and retired-user count plus per-owner direction/cache deltas.

Both polarities are retained; the repeat matches outputs, ROI/main/end-to-end metrics, phase bounds, ownership, banks and all per-turn/windows exactly. This establishes deterministic replay, not independent statistical replication. Native conditional-control errors include target/BTB effects; aggregate data cannot establish exclusive direction interference or causal wrong-path pollution.

![Overhead](../figures/06_overhead.svg)
![Interval sensitivity](../figures/07_intervals.svg)
![Predictor errors](../figures/08_errors.svg)
![Cache MPKI](../figures/09_cache.svg)
![Recovery/polarity](../figures/13_regimes.svg)

[Captions](../figures/README.md), [full compact matrix](../data/stage2c.csv), [post-marker windows](../data/recovery.csv), [aggregate summary](../../results/processed/stage2c/summary.json), [195 contrasts](../../results/processed/stage2c/isolation_cost_contrasts.json), [methodology](../controlled_isolation_methodology.md), [workload](../../benchmarks/source/stage2c/controlled.c), [assembly](../../benchmarks/source/stage2c/units.S), [configuration](../../configs/experiments/stage2c/full_system.py), [runner](../../scripts/analysis/stage2c/experiment.py). No absent Stage 2C report/status is fabricated; this page consolidates the actual saved aggregate evidence.

[Middle-interval IPC and all-cache MPKI table](metrics.md).

## Detailed controlled-characterization investigation

### 1. Motivation and research objectives

The implementation stage established that the five organizations route state correctly, but its tiny marked bodies were insufficient to characterize useful isolation costs. A short correctness workload can spend most of its time in scheduling, library calls and evidence export. Stage 2C therefore separated functional verification from controlled performance investigation. Its objective was to expose learning, sharing, geometry and instruction-cache regimes while holding useful completed computation constant, rather than obtain a single ranking of predictor organizations.

The comparisons require different references for different questions. P0M−P0 observes the effect of domain-aware routing and K/U separation together. P1−P0M isolates the incremental logical-reset organization; P2−P0M compares partitioning at approximately matched user storage; P3−P0M compares full private state; P2−P3 exposes reduced capacity/history geometry. These are measured contrasts, not additive causal penalties. A mode can improve performance by removing interference while still imposing a storage or implementation cost.

### 2. Architectural fundamentals behind the workloads

The local component associates a PC with a history entry, so matching branch PCs across domains makes cross-domain local-history sharing concrete. Global and choice tables instead depend on evolving outcomes, and kernel/unknown separation changes that evolution relative to P0. A branch source pattern therefore does not uniquely determine the final Tournament decision: history pollution, selector training, loop branches and target availability all matter. This is why native conditional-control errors remain labeled as such rather than being promoted to direction-only errors.

Instruction-cache pressure also interacts with placement. A large body can exceed capacity, but its branch stride can simultaneously alias in BTB and local-history tables. Removing one confound experimentally would require another configuration; it cannot be inferred away after seeing an unexpected result. The validated binary geometry is consequently part of the workload definition, not a secondary implementation detail.

### 3. Problems inherited from earlier stages

Repeated full-system boot and payload initialization under O3 would waste resources and complicate matching. The original Stage 2A checkpoint also resumed its already embedded program, rather than accepting arbitrary replacement work by changing a host argument. The old export sequence let registered processes exit before helper programs completed evidence collection, creating an address-space-reuse limitation for whole-envelope ownership. Stage 2C needed a reusable loader, a stable payload-ready architectural point and both registered processes held alive until simulation exit.

### 4. Alternatives and the selected design

A broad application sweep was deferred because ownership, switching cost and pattern interference first needed controlled explanations. Repeating tiny correctness bodies would preserve the same synchronization dominance. Conversely, very long unbounded work would hide transition learning and consume unnecessary simulator time. The selected factorial matrix retains all five modes, four intentionally different conditions and three well-separated measured interval regimes. Aggregate instrumentation supports the broad matrix; detailed FS provenance was planned but not executed within the completed scope.

### 5. Pilot rationale and actual execution intervals

Six A pilot cases using P0M/P1 measured achievable intervals, useful-body fractions, host duration and storage. They are reused in the primary matrix rather than repeated. Requested work units are deliberately distinct from retired instructions. A intervals 32/256/2,048 yield P0M median turns of 1,065/8,233/65,709 user instructions. C spans 1,057 to 260,272; D spans 10,862 to 688,814. This reaches substantially different learning regimes without claiming every workload attained exactly one million instructions.

Short turns expose switching and marker overhead; longer turns amortize them but can include interrupts or different steady-state aliasing. Each interval completes the same total units per process for that condition. Total retired instructions can still differ across intervals because loop, synchronization and nested-window instrumentation costs change. That distinction prevents a requested interval from being mistaken for a measured architectural count.

### 6. Loader, warm-up and synchronization methodology

A derived loader checkpoint removes the obsolete continuation's orphaned processes before accepting new readfile payloads. Each condition/interval/input/warm-up point then creates a payload-ready checkpoint after decoding the fixed binary and before executing its new O3 workload. Every mode restores that same point, processes startup callbacks and immediately activates O3. Predictor state is cold; no mode receives a different prelearned table. Warm-up executes a separate state copy so measured arithmetic can begin from the original seed.

Both domains register before either measured sequence, and blocking pipe tokens enforce alternating turns. Before each computation marker, guest ftrace records domain, PID and turn; analysis checks it against actual scheduler state. At the end B stays blocked while A performs final synchronization and exports ftrace directly. No new exec replaces a registered address space during export. This is a specific correction for the no-address-reuse scope, not general support for process destruction and CR3 recycling.

### 7. Workload A — low intended interference and relearning

The hypothesis is that the same predictable outcomes at eight shared branch PCs provide little destructive A/B competition, making reset and switching behavior easier to see. Its compact 100-byte function does not intentionally overflow L1I. The same useful work, 2,048 units per process, is distributed over three turn lengths. P0M's ROI costs fall from 82,554 to 68,626 to 66,506 cycles as interval overhead is amortized. P1's corresponding costs are 86,773, 69,150 and 66,577.

Thus P1 is 5.1106% above P0M at the shortest interval and only 0.1068% above at the longest. P2/P3 remain close to the control across these cases. The result supports a reset/relearning-sensitive low-interference regime, not a universal penalty per reset. Initial counter bias, loop/marker branches and history after system calls still contribute. Low intended interference is a workload design/control interpretation, not proof that every dynamic global-table interaction is absent.

### 8. Workload B — opposing shared-PC patterns

B uses eight conditional PCs shared exactly by A and B, but opposite domain-dependent outcomes in a 108-byte function. Reversing input polarity exchanges which domain takes the alternative path without changing the controlled placement. The hypothesis is that retaining separate user state can reduce the shared predictor's pattern competition. At interval 32, P0M/P2/P3 ROI costs are 91,250/90,580/90,564 cycles. At interval 256 they are 75,323/75,089/75,095. These are small benefits, not a wholesale removal of all frontend costs.

The aggregate conditional-control counts in the completed matrix support sharing sensitivity, but no completed FS direction-only join independently proves that all differences are conditional direction errors. P2 slightly outperforming P3 in the middle case is retained rather than discarded. Different history widths and finite training can change behavior even when the intended branch outcomes are simple. A strong claim about precise counter-index collisions throughout global history would require additional online evidence, not merely common PCs.

The long B case is especially important: P0M ROI cost rises to 200,000 cycles despite fewer transitions, and the B body contains 24,586 kernel instructions and 1,231 L1I misses. The long-interval anomaly is therefore not evidence that the predictor simply learns worse with more time. Measured intervals include asynchronous kernel activity. The record demonstrates why performance interpretation must consult instruction/privilege/cache populations rather than sort interval lengths and assume monotonic improvement.

### 9. Workload C — history-sensitive execution

C unrolls 32 conditional operations driven by a 13-bit recurrence with observed period 8,191. Its 1,813-byte function is much smaller than D's instruction footprint. Warm-up is 256 units and measured work 1,024 per process. P2's shorter global/local histories change the available context, while sharing and choice training can change how the recurrence is learned. The intended hypothesis is geometry sensitivity, not simply greater switch frequency.

At the middle interval, ROI costs P0/P0M/P1/P2/P3 are 865,601/870,168/986,029/1,016,690/985,066. P2 is 16.8384% above P0M and is slower than full-private P3. At interval 512, P2 and P3 cost 1,079,307 and 1,048,507 while P1 reaches 1,118,030. At the shortest interval, P2/P3 cost 1,239,791/1,212,185 against P0M 1,085,759. All values are preserved in the primary table rather than selecting only the largest contrast.

C cannot be reduced to transition count: longer intervals do not monotonically remove the geometry-dependent cost, and the relative ordering of reset and private modes changes. Aggregate error MPKI and post-marker windows provide complementary evidence of finite learning and aliasing. They do not identify a unique causal table or an exact recovery instruction. This strong conditional-prediction regime made C a useful selected middle-interval condition for Stage 3A's matched replacement study.

### 10. Workload D — instruction pressure plus frontend aliasing

D places 1,024 conditional branches in 64-byte blocks, producing a 65,540-byte function, larger than the 32 KiB L1I. Its branch PCs map to only 64 BTB indices, 32 full-bank local-history indices and 16 half-bank indices. The condition deliberately supplies substantial instruction-side activity, but the actual geometry means it combines streaming/conflict pressure with target/history aliasing. It is not a clean independent manipulation of only instruction-cache capacity.

P0M ROI costs are 2,897,957/2,748,745/2,719,567 across intervals 1/8/64. At interval 8, every isolated mode is within a few tens of cycles of the control; P2 is 34 cycles lower, not a large isolation benefit. Increasing useful instructions per turn reduces overall marked-body overhead, but does not expose a strong private-predictor advantage. The near-null outcome is scientifically useful because it contrasts with C's pronounced geometry sensitivity and later tests whether high miss pressure alone predicts replacement-policy benefit.

### 11. Measurement and analysis algorithm

```text
for each fixed condition, interval, seed and warm-up point:
    restore the same architectural checkpoint for all five modes
    validate independent outputs and exact useful-work totals
    corroborate both registrations and ordered turns with guest scheduler evidence
    difference native snapshots over each marked interval
    sum disjoint ROI intervals; separately retain main and end-to-end spans
    compute matched mode contrasts only after validation passes
```

Main uses elapsed ticks divided by the configured clock period, while native O3 cycles support IPC. Cache formula snapshots are reconciled with final native access/miss totals at all three cache levels. Their system-wide scope is retained. Whole-O3 aggregate provenance counts include setup/export and are not mislabeled as process-specific ROI events. Unavailable direction-only counts and exact recovery counters remain unavailable, not zero.

### 12. Matrix completeness, polarity and replay validation

The primary matrix is 4×3×5=60. The B reversed-polarity point adds five cases; one exact B/P0M repeat adds the sixty-sixth. Thirteen complete five-mode points support five matched contrasts in three scopes, producing 195 comparisons. All planned aggregate runs passed their independent output, scheduling, ownership, routing and counter checks. Earlier calibration failures remain separate from this accepted population.

Polarity testing asks whether the observation depends only on which domain gets a particular fixed outcome. It is not a set of statistically independent random inputs. The repeat matches outputs, turn instruction counts, ROI/main/end-to-end metrics, phase bounds, ownership, bank state and per-window data exactly. Host duration is excluded from architectural equality. Neither experiment licenses confidence intervals for a broader workload population.

### 13. Unexpected findings and preserved failures

Payload decoding under O3 was too costly for preparation; an early attempt was interrupted before main computation. An instruction-ABI marker under KVM caused initialization failure, motivating the existing image utility at the preparation barrier. An export protocol that let processes exit exposed the no-reuse ownership limitation, so the accepted protocol holds both alive. Cache vector snapshots originally used an interface that omitted formula values; accepted runs use the correct result interface and six final native crosschecks. These are setup/calibration lessons, not extra accepted scientific samples.

Null D contrasts, P2/P3 reversals and the B long interruption remain visible. Selection of C/D for replacement experimentation follows their contrasting regimes rather than pretending they establish all possible instruction-cache behavior. No broad application interaction matrix was executed.

### 14. Post-marker recovery and unresolved scope

Existing windows subdivide first/last turns and record actual retired-user offsets and control/cache behavior. Some very short turns produce zero-work subwindows, retained as marker calibration and excluded from learning claims. User glue and ftrace operations execute before the outer marker, while P1 may reset when the protected prediction owner first changes. Consequently these profiles are post-marker, not reset-aligned. A precise recovery time would require an online reset event with owner, generation, prediction sequence and retired-user count plus corresponding direction/cache window counters.

### 15. Lessons informing Stage 3A

The matrix supports four different regimes, not one universal isolation overhead. It also shows why P0M, fixed useful work, checkpoint matching and explicit execution boundaries are essential. C's middle case supplies a strong history/geometry contrast; D supplies heavy instruction pressure with almost no predictor-mode cycle contrast. Holding those existing points fixed makes a small replacement factorial design meaningful without claiming it replaces application evaluation. Detailed FS cache causality remains a separate unresolved objective.

### 16. Reproduction and evidence

[Compact complete measurements](../data/stage2c.csv), [middle-interval IPC/MPKI](metrics.md), [post-marker windows](../data/recovery.csv), [195 original contrasts](../../results/processed/stage2c/isolation_cost_contrasts.json), [methodology](../controlled_isolation_methodology.md) and [workload source](../../benchmarks/source/stage2c/controlled.c) preserve the evidence chain. The existing figures above visualize all modes and intervals without fabricated error bars. No simulation, trace join, metric regeneration or figure regeneration was performed for this narrative expansion.

### Reading the error and cache evidence together

The short A control illustrates why a private organization need not improve an already compatible pattern: P0M has 224 ROI conditional-control errors versus P3's 249. In short B, the corresponding counts are 393 and 316, consistent with stronger sharing sensitivity. Both comparisons concern native control errors, including target effects. They do not establish exact direction-error reductions at each workload PC. The distinction is especially important for D, whose placement aliases heavily in the BTB as well as local histories.

At the selected middle C point, P0M and P2 conditional-control MPKI are approximately 19.608 and 34.727, while L1I miss MPKI are approximately 1.771 and 2.055. In middle D, instruction misses are about 142 MPKI and control errors about 47.4 MPKI, yet the isolation cycle contrast is nearly null. The published error/cache figures retain the other intervals and modes. These quantities support characterization of different bottleneck regimes without assigning a causal number of lost cycles to either metric.
