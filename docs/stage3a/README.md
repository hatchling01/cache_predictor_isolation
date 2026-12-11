# Stage 3A — measured replacement interaction

**Four validated SRRIP experiments:** C interval 32, D interval 8; P0M/P2 each, matched to existing LRU reference. Same binary, input, work, checkpoint, warm-up, CPU and predictor; only L1I policy changes. L1D/L2 stay LRU to hold secondary replacement fixed.

Native RRIPRP inherits BRRIPRP: two-bit RRPV, btp=100, hit_priority=false. Validity plus RRPV 0–3; insert at 2, decrement toward 0 on hit (frequency priority), prefer invalid/max-RRPV candidates and age candidates toward 3. This is not hit-priority reset-to-zero. LRU uses recency timestamps. Native insertion still draws RNG, but btp=100 makes its insertion selection deterministic.

Classic-cache serialization (`src/mem/cache/base.cc:2080–2108`) stores bad_checkpoint, not cache data/timestamps. Accepted flags are false; policy checkpoint sections are empty, and base_set_assoc.cc:70–84 constructs fresh metadata. Changed-policy cold restore is source-supported and now exercised by four successful cases, not a general warm-state conversion. Stage 1 LRU snapshot calls are guarded by dynamic type checks (base_set_assoc.hh:152–158,222–228); SRRIP reports known_lru=false. The offline LRU victim oracle is not used as an SRRIP oracle.

## Complete measured comparison

**PASS**: 4/4 authorized cases validated. 5/5 persistent attempts consumed, including the preserved original KVM initialization failure. No retries beyond its explicitly authorized replacement.

## Processor comparison

ROI is the sum of computation-marker intervals; main includes switching/synchronization. IPC is retired instructions divided by native O3 cycles. Main cycle costs use elapsed simulated cycles.

| Case | Policy | ROI cycles | Main cycles | ROI retired instructions | ROI IPC | Conditional-control MPKI |
|---|---|---:|---:|---:|---:|---:|
| C_i32_P0M_s11 | LRU | 870,168 | 2,020,901 | 1,043,549 | 1.199250 | 19.608087 |
| C_i32_P0M_s11 | SRRIP | 863,113 | 1,979,525 | 1,043,549 | 1.209053 | 19.607129 |
| C_i32_P2_s11 | LRU | 1,016,690 | 2,177,046 | 1,043,549 | 1.026418 | 34.726687 |
| C_i32_P2_s11 | SRRIP | 1,011,430 | 2,129,917 | 1,043,549 | 1.031756 | 34.727646 |
| D_i8_P0M_s11 | LRU | 2,748,745 | 3,223,380 | 1,389,895 | 0.505647 | 47.397106 |
| D_i8_P0M_s11 | SRRIP | 2,748,752 | 3,226,539 | 1,389,895 | 0.505646 | 47.397106 |
| D_i8_P2_s11 | LRU | 2,748,711 | 3,222,875 | 1,389,895 | 0.505653 | 47.405020 |
| D_i8_P2_s11 | SRRIP | 2,748,780 | 3,226,016 | 1,389,895 | 0.505641 | 47.405020 |

## Relative SRRIP versus LRU cycle changes

| Case | ROI difference | ROI change | Main difference | Main change |
|---|---:|---:|---:|---:|
| C_i32_P0M_s11 | -7,055 | -0.8108% | -41,376 | -2.0474% |
| C_i32_P2_s11 | -5,260 | -0.5174% | -47,129 | -2.1648% |
| D_i8_P0M_s11 | +7 | +0.0003% | +3,159 | +0.0980% |
| D_i8_P2_s11 | +69 | +0.0025% | +3,141 | +0.0975% |

## L1I system-wide ROI counters

| Case | Policy | Accesses | Misses | Replacements | Miss MPKI |
|---|---|---:|---:|---:|---:|
| C_i32_P0M_s11 | LRU | 144,536 | 1,848 | 1,556 | 1.770880 |
| C_i32_P0M_s11 | SRRIP_FP_2bit | 145,158 | 848 | 763 | 0.812612 |
| C_i32_P2_s11 | LRU | 185,783 | 2,145 | 1,581 | 2.055486 |
| C_i32_P2_s11 | SRRIP_FP_2bit | 186,414 | 935 | 773 | 0.895981 |
| D_i8_P0M_s11 | LRU | 265,498 | 197,819 | 132,336 | 142.326579 |
| D_i8_P0M_s11 | SRRIP_FP_2bit | 265,492 | 197,838 | 132,355 | 142.340249 |
| D_i8_P2_s11 | LRU | 265,523 | 197,823 | 132,336 | 142.329457 |
| D_i8_P2_s11 | SRRIP_FP_2bit | 265,514 | 197,845 | 132,358 | 142.345285 |

## L1D system-wide ROI counters

| Case | Policy | Accesses | Misses | Replacements | Miss MPKI |
|---|---|---:|---:|---:|---:|
| C_i32_P0M_s11 | LRU | 7,800 | 0 | 0 | 0.000000 |
| C_i32_P0M_s11 | SRRIP_FP_2bit | 7,825 | 0 | 0 | 0.000000 |
| C_i32_P2_s11 | LRU | 8,214 | 0 | 0 | 0.000000 |
| C_i32_P2_s11 | SRRIP_FP_2bit | 8,248 | 0 | 0 | 0.000000 |
| D_i8_P0M_s11 | LRU | 6,882 | 213 | 178 | 0.153249 |
| D_i8_P0M_s11 | SRRIP_FP_2bit | 6,887 | 213 | 178 | 0.153249 |
| D_i8_P2_s11 | LRU | 6,885 | 213 | 178 | 0.153249 |
| D_i8_P2_s11 | SRRIP_FP_2bit | 6,894 | 213 | 178 | 0.153249 |

## L2 system-wide ROI counters

| Case | Policy | Accesses | Misses | Replacements | Miss MPKI |
|---|---|---:|---:|---:|---:|
| C_i32_P0M_s11 | LRU | 1,554 | 5 | 5 | 0.004791 |
| C_i32_P0M_s11 | SRRIP_FP_2bit | 760 | 4 | 4 | 0.003833 |
| C_i32_P2_s11 | LRU | 1,573 | 4 | 4 | 0.003833 |
| C_i32_P2_s11 | SRRIP_FP_2bit | 765 | 4 | 4 | 0.003833 |
| D_i8_P0M_s11 | LRU | 134,355 | 43 | 43 | 0.030938 |
| D_i8_P0M_s11 | SRRIP_FP_2bit | 134,374 | 43 | 43 | 0.030938 |
| D_i8_P2_s11 | LRU | 134,355 | 43 | 43 | 0.030938 |
| D_i8_P2_s11 | SRRIP_FP_2bit | 134,377 | 43 | 43 | 0.030938 |

The comparison CSV additionally contains main and end-to-end IPC, retired/user/kernel instructions, predictor counters and all three cache levels. MPKI uses retired instructions in the stated measurement interval; cache statistics are not process-specific.

## Predictor–replacement interaction

I = (SRRIP P2 − SRRIP P0M) − (LRU P2 − LRU P0M). Normalization uses LRU/P0M cycles in the same interval. Positive I means a larger measured isolation overhead under SRRIP.

| Workload | Interval | LRU isolation cycles (%) | SRRIP isolation cycles (%) | Interaction cycles | I / LRU P0M |
|---|---|---:|---:|---:|---:|
| C | roi | +146,522 (+16.8384%) | +148,317 (+17.1840%) | +1,795 | +0.2063% |
| C | total_main | +156,145 (+7.7265%) | +150,392 (+7.5974%) | -5,753 | -0.2847% |
| C | end_to_end | +154,931 (+1.8912%) | +149,230 (+1.8297%) | -5,701 | -0.0696% |
| D | roi | -34 (-0.0012%) | +28 (+0.0010%) | +62 | +0.0023% |
| D | total_main | -505 (-0.0157%) | -523 (-0.0162%) | -18 | -0.0006% |
| D | end_to_end | +69 (+0.0007%) | -125 (-0.0014%) | -194 | -0.0021% |

## Validation and limits

All selected cases are journal-confirmed PASS after configuration comparison and independent output/equal-work checks. Each requires both registrations before warm-up, scheduler evidence, original-owner lifecycle accounting, zero routing violations, balanced outstanding predictions, and all six native cache access/miss crosschecks. L1I uses RRIPRP/BRRIPRP with two-bit RRPV, btp=100 and hit_priority=false; L1D/L2 retain LRU. Checkpoints and the simulator executable are reused.

Two controlled workloads, two predictor modes, one input each; no independent statistical replications. System-wide cache counters. Conditional-control errors include target/BTB effects; no direction-only or causal wrong-path claim. SRRIP is two-bit frequency-priority, L1I only. IPC uses native O3 cycles, while main/end-to-end cost uses elapsed cycles. Logical predictor resets model no physical reset latency.

These are measured matched contrasts, not additive causal penalties. No detailed trace was collected; cache differences cannot establish wrong-path pollution or marginal causal cache cost. The preserved KVM initialization failure is excluded from experimental measurements. Failed and unavailable comparisons remain explicitly missing.

## Resource expenditure and evidence

Successful simulation wall time: 231.642 s. Maximum simulator RSS: 17,069,568 KiB (16.279 GiB). Task elapsed before packaging: 290.619 s. Simulation invocations retain 120 s limits, analyzer 20 s, complete pilot 150 s. No simulator rebuild, new checkpoint, download, installation or detailed trace.

The evidence ZIP contains all new processed runs, five-attempt policy and attempt journals, the consolidated CSV/summary/report, generated configuration/analyzer, pilot/test/analysis scripts, and selected raw configuration, statistics, scheduling, ownership and host-cost evidence. Large raw snapshots, executables, resources and checkpoints remain at their original local paths. Every ZIP input has a SHA-256 inventory.

Preserved failures: [{"case": "C_i32_P0M_s11", "error": "RuntimeError('Simulation failed; retained console: /mnt/c/Users/USER/Downloads/computer_systems_project/cache_predictor_isolation/results/raw/stage3a/C_i32_P0M_s11_SRRIP/console.log')", "number": 1, "output": "/mnt/c/Users/USER/Downloads/computer_systems_project/cache_predictor_isolation/results/raw/stage3a/C_i32_P0M_s11_SRRIP", "replacement_of": null, "status": "FAILED"}]


![Miss comparison](../figures/10_replacement_misses.svg)
![Execution comparison](../figures/11_replacement_cycles.svg)
![Interaction](../figures/12_interaction.svg)

C misses drop 1,848→848 and 2,145→935, shrinking isolated-minus-shared miss contrast 297→87 (−210). Both ROI times improve, yet relative isolation overhead rises 16.838%→17.184% because P0M improves proportionally more. Main overhead falls 7.727%→7.597%. Miss minimization and relative overhead minimization differ.

D has about 142 L1I MPKI but +7/+69 ROI cycles, near-null sensitivity. Streaming/aliasing with limited retainable reuse is a mechanism-consistent interpretation, not proven causality. L1D ROI misses remain 213 and L2 43 in all D cells. C L1D misses remain zero; L2 is 5→4 for P0M and 4→4 for P2. High pressure alone does not predict replacement effectiveness.

One initial KVM attempt failed because the ordinary group context lacked /dev/kvm access. The user authorized group membership, API-12 non-root verification and one distinct replacement linked to attempt 1; ceiling increased explicitly to five. Original failure remains FAILED, not experimental data. Four accepted runs consume the remaining attempts. Timeouts (120/20/150 s), group cleanup, locking, immutable failure evidence, journal reservation and preflight remain enforced.

[Original report](../../reports/STAGE3A_REPORT.md), [all numeric fields/scopes](../data/stage3a.csv), [exact derivation](../interaction_model/README.md), [configuration](../../configs/experiments/stage3a/full_system.py), [analyzer](../../scripts/analysis/stage3a/analyze.py), [runner copy](../../scripts/run/stage3a_pilot.py). One input per condition, no confidence intervals or detailed FS causal attribution.
