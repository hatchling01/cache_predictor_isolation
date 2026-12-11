# Stage 2C — aggregate characterization complete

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
