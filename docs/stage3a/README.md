# Stage 3A — measured replacement interaction

## Key Findings, Insights and Implications

* C's large L1I miss reductions improve both absolute ROI times while increasing the relative isolation overhead.
* The measured miss-count contrast shrinks 297?87 without establishing a causal wrong-path pollution reduction.
* Interaction changes sign across C's ROI/main boundaries; D remains nearly insensitive despite high miss pressure.
* Four controlled cells support exact descriptive contrasts, not statistical generalization, predictive regression or validated adaptation.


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

## Detailed replacement-interaction investigation

### 1. Motivation and research objectives

Stage 2C showed that predictor isolation costs depend on branch pattern, history geometry and execution interval. It did not establish whether changing instruction-cache replacement would change the isolated-versus-shared contrast. Stage 3A therefore used a small matched factorial pilot: two existing controlled conditions, two predictor organizations and two replacement policies. The objective was an exact measured interaction, including null outcomes, rather than a new adaptive implementation or a broad replacement-policy ranking.

### 2. Architectural fundamentals of replacement

LRU records recent use and chooses the least recently touched candidate. Its effectiveness depends on recency predicting reuse. SRRIP instead maintains a small re-reference prediction value; an entry with a distant predicted reuse is an eviction candidate. In this implementation two-bit RRPV has values zero through three, with three most replaceable. Frequency-priority hits decrement toward zero, so repeated hits strengthen retention gradually. This differs from the hit-priority variant that immediately promotes every hit to the strongest state.

### 3. Inherited problems and experimental controls

A new policy could accidentally change other cache parameters, checkpoint behavior or instrumentation assumptions. The earlier observer included LRU timestamp snapshots, which would be unsafe if blindly cast onto SRRIP metadata. Existing checkpoints also needed source-based interpretation: they do not serialize resident classic-cache contents, so there is no valid saved timestamp state to reinterpret as RRPV. These compatibility questions were settled before the bounded run authorization; preparation itself did not establish runtime success.

### 4. Alternatives considered

Changing all cache levels would combine instruction-side retention with data-side and lower-level policy effects. Rebuilding a new policy would add implementation validation and compiler cost when native RRIP was already available. Expanding to many intervals or applications would exceed the bounded question. The selected native two-bit policy and four existing middle-interval cases provide a controlled first interaction measurement. They do not establish that RRIP is optimal, that another variant would behave similarly, or that the chosen inputs represent applications.

### 5. Selected L1I-only design

Only L1I replacement changes. L1D/L2 remain LRU with identical sizes, associativity, latency and other settings; the processor and predictor organizations stay fixed. This keeps the policy variable narrow, although changed L1I timing can still alter traffic reaching other levels. C/P0M and C/P2 reuse the interval-32 checkpoint; D/P0M and D/P2 reuse interval 8. All use the same binaries, useful totals, seeds and warm-up as their previously validated LRU reference points.

### 6. Native algorithm and metadata behavior

```text
insert a valid line: RRPV = 2
on a hit: decrement RRPV toward 0
choose victim:
    prefer invalid entry
    otherwise select maximal RRPV candidate
    age candidates toward maximum 3 when required
```

Native RRIPRP inherits BRRIPRP, configured `num_bits=2, btp=100, hit_priority=False`. The insertion path may still draw a random number, but every draw chooses the same insertion category at 100%. Candidate ordering resolves equal priority. These details matter because the experiment evaluates this actual frequency-priority implementation, not an unspecified generic RRIP label.

### 7. Compatibility architecture

BaseCache serialize/unserialize stores the dirty-data validity flag; accepted checkpoints mark it false. Replacement-policy sections contain no saved LRU table, and cache construction instantiates fresh metadata. The four accepted executions exercise the changed-policy cold-restore path; they do not validate conversion of warm cache state. Instrumentation uses a dynamic LRU-type guard before timestamp access and records unknown-LRU metadata for SRRIP. An unfiltered LRU replay is not an SRRIP victim oracle and was not misused as one.

### 8. Matched experimental design

For each workload, the four cells are LRU/P0M, LRU/P2, SRRIP/P0M and SRRIP/P2. Existing LRU data supplies two cells and the new runs supply two. P0M separates K/U state while sharing protected-user tables; P2 retains private half-entry user state. Thus predictor routing and policy changes are not conflated with returning to P0's all-domain baseline. Each cell has the same completed useful computation. The design supports an exact contrast at the measured point, not independent statistical estimation over a population.

### 9. Validation and bounded execution

Acceptance requires expected outputs, equal useful totals and matched retired ROI user instructions, independently corroborated registrations/turns, balanced original-owner histories, zero routing violations and six native cache access/miss crosschecks. Configuration comparison permits only the intended L1I replacement difference. A successful simulator exit alone is insufficient. All four accepted cases passed these requirements. The original KVM initialization failure remains a consumed attempt outside the scientific dataset, with a distinct explicitly authorized replacement linked to it.

The safeguarded launcher limits simulation to 120 seconds, offline analysis to 20 and each complete invocation to 150, with separate Linux sessions, group termination and verified cleanup. A persistent five-attempt ceiling, exclusive lock, prelaunch device/API checks and result-directory protection prevent silent reruns. Actual execution was non-root. These safeguards protect the evidence process; they are not part of the simulated microarchitecture or a source of modeled performance gains.

### 10. Workload C: cache and processor findings

The complete tables above show L1I misses falling from 1,848 to 848 under P0M and 2,145 to 935 under P2, roughly 54–56% reductions. Replacements also fall from 1,556 to 763 and 1,581 to 773. ROI retired instructions remain 1,043,549. L1D misses remain zero; L2 changes from five to four for P0M and stays four for P2. The observed improvement is instruction-side and does not require claiming a broad change in data-cache behavior.

Conditional-control MPKI changes only marginally: approximately 19.608 to 19.607 for P0M and 34.727 to 34.728 for P2. This matters because the large instruction-miss reduction is not accompanied by a similarly large improvement in branch-control accuracy. It is consistent with altered retention/timing under essentially similar control-error populations, but aggregate counters do not prove a unique reuse mechanism or exclude timing feedback. No direction-only or causal provenance claim is substituted for that evidence.

### 11. Absolute improvement versus relative overhead

C/P0M saves 7,055 ROI cycles; C/P2 saves 5,260. Both execute faster, but the difference between them grows from 146,522 to 148,317 cycles. The relative isolation denominator also changes: P0M becomes faster. Consequently relative ROI overhead increases from 16.838% to 17.184%, despite fewer misses in both modes. The isolated-minus-shared miss-count contrast simultaneously shrinks from 297 to 87. These are different functions of the same measurements, not contradictory results.

Main-interval savings are larger: 41,376 cycles for P0M and 47,129 for P2. Main isolation overhead decreases from 7.727% to 7.597%. Initialization, synchronization, kernel activity and scope boundaries contribute to main/end-to-end behavior, so their gains cannot be assigned exclusively to the instructions inside the computation markers. The full CSV retains each scope's retired instructions and native IPC separately from elapsed cycles.

### 12. Workload D: the meaningful near-null result

D exhibits approximately 142 L1I miss MPKI under both policies. Miss counts change slightly upward, 197,819→197,838 and 197,823→197,845; ROI cycles rise only seven and 69. Conditional-control MPKI remains approximately 47.4, and L1D/L2 ROI misses remain 213/43. The result supplies no substantial performance benefit despite intense instruction-cache traffic. Streaming/conflict behavior and strong frontend aliases are plausible reasons that alternative retention has little leverage, but the pilot does not causally isolate them.

### 13. Interaction derivation across execution scopes

For each fixed scope, subtract the SRRIP shared-user cell from its isolated cell, then subtract the corresponding LRU difference. C ROI gives `(1,011,430−863,113)−(1,016,690−870,168)=+1,795`. Main gives `(2,129,917−1,979,525)−(2,177,046−2,020,901)=−5,753`. End-to-end yields −5,701. D's corresponding contrasts are +62, −18 and −194. Normalization always uses the same-scope LRU/P0M reference, not a denominator selected to make effects appear larger.

The [mathematical table](../interaction_model/README.md) and [full-precision CSV](../data/interaction.csv) retain all normalized values. C ROI/main/end-to-end are approximately +0.206282%, −0.284675% and −0.069590%. D's are +0.002256%, −0.000558% and −0.002104%. These exact four-cell identities are not a fitted predictive or causal model.

### 14. Outside-ROI arithmetic and scientific limits

Subtracting ROI interaction from main interaction gives −7,548 cycles for C and −80 for D. End-to-end outside-ROI interactions are −7,496 and −256. This arithmetic locates the sign reversal outside the computation ROI without claiming which kernel instruction, cache event or overlap caused it. Equal useful application work does not guarantee identical asynchronous kernel instruction counts. Dividing cycle gains by miss reductions would not establish a causal miss penalty, because latency overlap, frontend starvation and execution timing are not held independently fixed.

### 15. Lessons and proposed design implications

The pilot supports two conclusions: replacement can change the measured isolation contrast, and high instruction pressure does not guarantee replacement leverage. It does not support an online policy selector yet. A future controller would need observable reuse/bottleneck signals, explicit transition costs, protected accounting and a broader evaluation. Predictor isolation guarantees must remain fixed; the project does not propose weakening them merely to improve a performance ratio. The existing adaptive design is a conceptual research direction, not a measured mitigation.

### 16. Reproduction, provenance and exclusions

The [original numerical report](../../reports/STAGE3A_REPORT.md), [all-scope comparison CSV](../data/stage3a.csv), [policy-aware analyzer](../../scripts/analysis/stage3a/analyze.py), [configuration](../../configs/experiments/stage3a/full_system.py) and [safeguarded runner](../../scripts/run/stage3a_pilot.py) preserve the accepted path. The exhausted journal and large raw evidence remain local. One input per controlled condition, no independent statistical replications, shared caches and target structures, no detailed FS wrong-path attribution and no physical predictor-reset latency remain explicit limitations. No pilot, test or plotting script was rerun for this expansion.
