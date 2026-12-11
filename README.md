# Cost of Cache Replacement with Branch Predictor Isolation

## Executive summary

**Measured:** changing only L1I from LRU to frequency-priority two-bit SRRIP reduces workload C's L1I misses **1,848→848** with shared-user prediction and **2,145→935** with partitioned prediction. Both computation ROI times improve, yet relative ROI isolation overhead rises **16.838%→17.184%**. Main-interval overhead falls **7.727%→7.597%**. Exact cycle interactions are **+1,795 ROI, −5,753 main, −5,701 end-to-end**. Workload D has approximately **142 L1I miss MPKI** yet nearly null replacement sensitivity. High cache pressure alone does not predict policy effectiveness.

The revised submission closes with validated mechanisms and controlled measurements, not general processor security or representative application speedups. Stage 2C aggregate characterization is complete; detailed full-system provenance and exact reset-aligned recovery remain unresolved. Adaptive mitigation is **proposed only**; deferred stages are not claimed complete.

## Abstract and motivation

Predictor isolation limits selected cross-domain predictor interference but changes speculative fetch paths and timing in shared caches. A fetched line can change replacement metadata before recovery, and accepted requests can complete after squash. Thus isolation cost may interact with cache replacement. We establish a pinned baseline, request-level provenance observers, actual guest scheduling and an online ownership contract; implement five conditional-direction predictor organizations; characterize four controlled workloads; and evaluate a bounded two-by-two LRU/SRRIP interaction design. The contribution is a sequence of scoped validations and exact measured contrasts, not a general causal pollution model.

## Documentation navigation

* [Baseline](docs/stage0/README.md)
* [Speculative provenance](docs/stage1/README.md)
* [Full-system Linux](docs/stage2a/README.md)
* [Predictor ownership/isolation](docs/stage2b/README.md)
* [Controlled characterization](docs/stage2c/README.md)
* [Replacement interaction](docs/stage3a/README.md)
* [Architectural implications](docs/architectural_analysis/README.md)
* [Exact interaction model](docs/interaction_model/README.md)
* [Proposed adaptive design](docs/mitigation_design/README.md)
* [Reproduction](docs/reproducibility/README.md)
* [Limitations](docs/limitations/README.md)

[Figure gallery](docs/figures/README.md) · [Compact datasets](docs/data/README.md) · [Reports](reports/) · [Patches](patches/) · [Configurations](configs/) · [Tests](tests/).

## Computer architecture background

An out-of-order CPU predicts branches, fetches, decodes and renames instructions, executes around dependencies and retires in order. Misprediction restores speculative state and redirects fetch; completed cache effects are not automatically undone. Tournament direction prediction combines per-PC local histories, local/global two-bit counters and a choice table. Local histories capture branch-specific patterns while global history captures recent outcomes across branches. Saturating counters trade responsiveness against hysteresis; the choice predictor learns which component is better.

LRU retains recently touched lines and evicts the least recent candidate. Frequency-priority SRRIP stores a two-bit predicted re-reference distance, inserts at RRPV 2, decrements toward zero on hits and ages toward eviction value 3. Hit metadata changes can affect later victims even without a miss. Consequently, miss counts alone do not characterize speculative behavior, useful retention or execution time.

## Research questions and contributions

1. Can ancestry and cache lifetimes be observed without changing architectural execution? Stage 1 validates request-level observers, unknown/mixed classifications and unfiltered LRU replay.
2. Can original ownership survive delayed speculative updates and recovery? Stage 2B captures immutable owner/bank/generation and independently tests stale rejection and private-state retention.
3. How do switching frequency, destructive sharing and history geometry change isolation cost? Stage 2C provides all five modes across four conditions and three actual measured interval regimes.
4. Does instruction-cache replacement alter the isolation contrast? Stage 3A establishes scope-dependent interaction and preserves the high-pressure near-null result.

## Complete experimental architecture

![Project workflow](docs/figures/01_workflow.svg)

Figure 1: evidence dependencies from baseline through measured replacement interaction; proposed adaptation is distinct from completed implementation.

One X86 O3 hardware thread/core, four-wide pipeline, ROB 192, LQ/SQ 32, fetch buffer 64 bytes and queue 32. Requested 3 GHz is represented by 333 ps ticks. L1I/L1D: 32 KiB, L2: 512 KiB; all eight-way with 64-byte lines, no prefetchers. One channel/rank DDR4-2400 provides 16 GiB backing. Full-system Linux 5.4.49/Ubuntu 18.04 sees mem=512M, with nopti/nokaslr and KVM preparation followed by O3 measurement. SimpleBTB/RAS/indirect state stays shared. Cache policy is LRU except the explicit Stage 3A L1I SRRIP variable.

gem5 v26 upstream is pinned to `fed0e07e930fecf1e73dce94dd44e69a5bf70c46`; final isolation simulator commit is `030b98be3d6f436035be178e8b9b3072aca64250`. Source patches and executable fingerprints are retained. [Environment and reproduction](docs/reproducibility/README.md).

## Implemented conditional-direction isolation

| Mode | Protected-user organization | Kernel / unknown | Persistent logical bits |
|---|---|---|---:|
| P0 | Legacy all-domain shared bank | Shared baseline | 59,405 |
| P0M | One full shared A/B bank | Separate full banks | 178,345 |
| P1 | Shared user bank reset on A/B transition; generation-safe | Separate full banks | 178,411 |
| P2 | Two half-entry private banks | Separate full banks | 176,308 |
| P3 | Two full private banks | Separate full banks | 237,750 |

Full bank: 2,048 local counters/histories, 8,192 global/choice counters; histories 11/13 bits. Half: 1,024/1,024/4,096/4,096 entries; histories 10/12 bits. Two-bit counters initialize to zero with threshold 1. PC local-history indexing retains instShiftAmt=0; global/choice indices use history without PC XOR. P2 matches user entry count but uses 2,037 fewer history bits than P0M, so exact bit matching is not claimed. Add four routing bits per live banked prediction, or 68 in P1 including saved generation. These are logical encodings, not physical area/energy/timing.

Online classification combines privilege and cooperatively registered CR3 corroborated by guest scheduler evidence; unknown stays unknown. Original owner/bank/history/generation survives resolution, speculative update, training and squash. P1 rejects stale updates and releases terminal histories. Its logical flush has **zero modeled physical clearing latency**. BTB, RAS, indirect prediction and shared caches are not isolated. [Architecture, formulas and implementation pseudocode](docs/stage2b/README.md).

## Methodology and validation

Stage 0 establishes native outputs, cache working-set sensitivity, configurations, parser/accounting checks and deterministic counters. Stage 1 reconciles request IDs, event partitions, MSHR lifetimes, cache metadata and independent LRU victim order. Dijkstra/Patricia/qsort are whole-program feasibility baselines, not application interaction experiments. Full-system stages then use actual scheduler transitions, independent ftrace and controlled A/B work markers. Stage 2C/3A register both processes before warm-up and hold both address spaces alive during export.

Matched comparisons hold useful work, guest binary, input, checkpoint, warm-up and CPU constant. **ROI** sums disjoint marked computation; **main** spans first begin to final end including switching/kernel/synchronization; **end-to-end** starts at O3 activation and includes final handshake but excludes evidence export. Cache counters are system-wide. IPC uses native O3 cycles, while elapsed main/end-to-end costs are separately measured. Independent outputs, scheduler markers, original-owner lifecycle balance, zero bank-routing violations and six cache-counter crosschecks gate accepted results. Deterministic equality is not independent statistical replication.

## Principal measured results

Stage 0 branch: 2,146,027 cycles / 2,582,181 instructions; three runs match 1,700 counters. Stage 1: 195 wrong-associated L1I fills, 58 evictions, 126,645 touches and 8,643 later committed hits on 92 lines. These establish association/lifetime/reuse, not causal avoidable costs. Stage 2A restores match 43,184 counters. Stage 2B counts 3,399 production-core assertions and validates all five modes.

Stage 2C has **60 primary + five polarity + one repeat = 66** accepted aggregate cases, **13 full five-mode points** and **195 matched contrasts**. A highlights reset/switch overhead under low intended interference; B exposes opposing-pattern aggregate sharing sensitivity; C stresses reduced history geometry; D combines instruction footprint and frontend aliasing. Actual retired-user turn lengths, IPC, control MPKI, cache MPKI and nonmonotonic results appear in [the complete characterization](docs/stage2c/README.md).

| Stage 3A case | ROI cycles LRU → SRRIP | Main cycles LRU → SRRIP | L1I ROI misses LRU → SRRIP |
|---|---:|---:|---:|
| C/P0M | 870,168 → 863,113 | 2,020,901 → 1,979,525 | 1,848 → 848 |
| C/P2 | 1,016,690 → 1,011,430 | 2,177,046 → 2,129,917 | 2,145 → 935 |
| D/P0M | 2,748,745 → 2,748,752 | 3,223,380 → 3,226,539 | 197,819 → 197,838 |
| D/P2 | 2,748,711 → 2,748,780 | 3,222,875 → 3,226,016 | 197,823 → 197,845 |

All four new cases pass. C ROI instructions: 1,043,549; D: 1,389,895, identical across corresponding policy cells. C IPC improves from 1.199250/1.026418 to 1.209053/1.031756 (P0M/P2); D stays approximately 0.50565. C's L1I miss-count contrast shrinks 297→87. [Complete Stage 3A tables](docs/stage3a/README.md) retain end-to-end cycles, control error counts/MPKI, L1I accesses/misses/replacements, L1D/L2 metrics and validation. [Machine-readable measurements](docs/data/stage3a.csv).

![Replacement miss counts](docs/figures/10_replacement_misses.svg)
![Normalized interactions](docs/figures/12_interaction.svg)

## Mathematical interaction model

For a fixed scope, let `T0=T(LRU,P0M)`, `Delta_r=T(r,P0M)-T0`, `Delta_p=T(LRU,p)-T0`. Define `I=T(r,p)-T(r,P0M)-T(LRU,p)+T0`; then `T=T0+Delta_r+Delta_p+I` is an exact four-cell identity. Normalize I by same-scope T0. C ROI/main/end-to-end I is +1,795/−5,753/−5,701 cycles; D is +62/−18/−194. All six are independently recomputed from saved cells in [the mathematical analysis](docs/interaction_model/README.md).

C has a negative miss interaction (−210), but positive ROI cycle interaction: shared prediction improves proportionally more. Main/end-to-end include kernel and synchronization, reversing the sign. Outside-ROI differences can be decomposed arithmetically, not causally assigned to an event stream. Equal useful work need not imply equal asynchronous kernel instructions. No regression, prediction of unseen settings or causal per-miss penalty is fitted.

## Architectural implications and proposed mitigation

Temporal flushing can hurt short intervals; retained private state can remove conditional-table sharing; history width/aliasing can dominate capacity comparisons. Replacement can reduce reusable-code misses without minimizing relative isolation overhead. D's high pressure and near-null benefit motivate measuring reuse opportunity and frontend bottlenecks, not just miss rate. [Interpretation](docs/architectural_analysis/README.md).

**Proposed only:** a slow per-owner controller could use committed-code reuse, evicted-line refetch, fetch starvation and recovery counters to adapt L1I insertion/ranking while keeping the selected predictor isolation policy fixed. It must use only current/past online signals, preserve unknown ownership, account for metadata transitions and avoid shared-controller leakage. Isolation guarantees must never be relaxed for performance. [Signals, state costs, pseudocode and conceptual architecture](docs/mitigation_design/README.md). No implementation or validated benefit exists for this design.

## Limitations and future research

Cooperative registration is not general Linux ownership. Conditional-direction banking is not complete predictor or processor security. Stage 3A covers one input per two controlled workloads and one alternative policy, without independent replications or real-application interaction experiments. Cache statistics are system-wide; control errors include target effects. No physical reset latency, exact reset-aligned recovery or detailed FS causal wrong-path attribution is established. Stage 1 remains request-level SE association. [Complete limitations](docs/limitations/README.md).

## Reproduction and submission scope

Build/run commands are documented, not executed during closure. Use [reproducibility](docs/reproducibility/README.md), source patches, pinned hashes and local resource/checkpoint manifests. Stage 3A's five-attempt budget is exhausted; do not reset or rerun it. Figure generation uses compact existing-data extracts only. Executables, builds, traces, disk images and checkpoints stay local; third-party redistribution terms require review.

The original development repository and complete history remain preserved locally. This separate clean repository is the final technical submission snapshot extracted from the verified evidence archive; it contains no original development Git objects. Provenance is retained through source patches, original simulator commit identifiers, executable fingerprints and evidence manifests. Large raw traces, simulator binaries/builds, checkpoints and disk images remain outside this snapshot. The historical oversized-object blocker applies to the original repository, not this fresh repository. The clean submission is published at https://github.com/hatchling01/cache_predictor_isolation; this expansion preserves that snapshot?s scientific scope.

[Original archive inventory](FILE_INVENTORY.json) records the verified extraction baseline. [Clean-release inventory](CLEAN_RELEASE_INVENTORY.json) records this snapshot after publication-only changes and documented exclusions.



## 1. Research framing: from isolation mechanisms to coupled architectural cost

A predictor and a cache are often introduced as independent components: the first guesses future control flow, while the second retains recently useful memory blocks. Execution connects them. A predicted branch changes which instruction addresses are requested, those requests compete for finite cache sets and transaction resources, and their eventual resolution changes which consumers retire. Resetting or partitioning conditional-direction state can therefore change cache traffic without changing the program's intended output. This project studies that coupling through controlled evidence rather than assuming that an isolation mechanism has one context-independent performance penalty.

The security motivation is cross-domain influence over shared prediction state. The experiments do not establish an exploit or a complete defense. Instead they ask what happens to execution and cache replacement after implementing a precisely scoped conditional-direction isolation contract. This distinction permits rigorous functional claims about table routing while avoiding unsupported claims about shared targets, returns, caches, translation or scheduling. The architectural contribution is a validated mechanism and an experimental decomposition, not a declaration that the whole processor is secure.

## 2. How speculation creates persistent cache consequences

The reorder buffer allows instructions from a predicted path to enter the pipeline before older branches resolve. If prediction is correct, this overlap hides latency; if not, the processor discards younger work and redirects fetch. Retirement enforces architectural correctness, but not every microarchitectural effect waits for retirement. An instruction-cache lookup can update replacement metadata on a hit, allocate an MSHR on a miss or launch a lower-level transaction. Once accepted, that transaction can finish after the frontend has abandoned its original path.

This explains two different forms of persistence. A speculative hit may alter the order in which later lines become victims without allocating a new line. A miss may install a line after recovery, possibly displacing another line. Neither effect is automatically harmful. The installed line may soon be used by committed instructions, and a touched line may be useful on another path. A causal evaluation would need a valid alternative execution with those effects changed; an event label alone does not supply that counterfactual.

![Instruction/cache lifecycle](docs/figures/02_instrumentation.svg)

Figure 2 interpretation: branch, instruction-consumer and request lifetimes overlap without being identical. The diagram identifies the recorded relationships; it does not declare every arrow a causal performance penalty. Unknown and mixed associations are retained throughout the analysis.

## 3. Prediction history, interference and recovery

Tournament prediction combines several finite structures. A local-history table maps a PC to recent outcomes of branches sharing that index; local counters learn patterns in that history. A global history summarizes outcomes across branches and indexes another counter table. Choice counters learn which component to trust. Sharing can therefore occur both through PC-index collisions and through common evolving history. A process switch does not necessarily erase the previous process's contribution, and kernel execution can perturb shared history even when user code placement is unchanged.

Speculative histories are advanced when predictions are made so subsequent predictions can exploit recent guessed outcomes. They must later be corrected or restored if those guesses are wrong. This creates a lifecycle problem for isolation: saved indices and histories describe the state that existed at prediction, not whichever process happens to be active at training. An implementation that selects a bank only at lookup but uses current ownership at recovery is not functionally isolated. The project treats immutable ownership as part of the predictor algorithm, not merely a label attached to output logs.

## 4. Why validation progressed through separate stages

The investigation was ordered to prevent one uncertainty from masquerading as another. Stage 0 checks correct execution, configuration and deterministic counters. Stage 1 adds observers and tests equivalence before interpreting their new events. Stage 2A establishes actual Linux scheduling rather than assuming that a hardware context field names a process. Stage 2B resolves online ownership before changing the conditional tables. Stage 2C measures controlled regimes after correctness is established. Stage 3A changes one cache-policy variable only after selecting and validating matched references.

This progression also limits the conclusions. The existence of a successful full-system workload does not imply that every branch already has a validated OS identity. A component noninterference test does not establish application performance. A large miss reduction does not establish lower relative isolation overhead. At each transition, the acceptance evidence addresses a specific contract and leaves deferred objectives explicit. The published snapshot preserves those boundaries instead of treating the sequence as one undifferentiated successful experiment.

## 5. Establishing trustworthy observation rather than complete labels

Stage 1 assigns stable Request identities and parent links through cloning, observes branch ancestry at fetch creation, and joins later consumer retirement/discard. MSHR merges preserve multiple contributors rather than creating an invented fill per target. Independent unfiltered replay checks the actual LRU placement and timestamp stream. These checks answer whether the observer's accounting is internally and externally consistent. They do not remove the limitations of variable-length instructions, shared buffers, ambiguous byte association or unretired endpoint state.

The measured baseline has 93.9458% precise-associated L1I coverage. Reporting the remaining 6.0542% mixed/unknown is part of the result, not an admission that should be hidden by assigning those records to a convenient class. Similarly, predictions, execution resolutions and committed branches have different denominators. The recorded 195 wrong-associated fills and 58 evictions are request-level associations; the conservative after-squash subset demonstrates persistence, while later useful hits demonstrate that persistence need not mean uselessness.

## 6. From application feasibility to execution-domain experiments

Dijkstra, Patricia and qsort establish that the platform executes diverse real code with independently checked outputs. Their instruction/data-cache behavior differs substantially: Patricia has strong instruction pressure, qsort substantial data and branch activity, and Dijkstra comparatively low instruction miss MPKI. However, these are Stage 1 whole-program baselines. They are not evidence for isolation–replacement interaction in applications, because the controlled full-system domain/policy comparisons were not performed on them.

For the isolation investigation, actual guest scheduling was necessary. Linux tasks alternate on one hardware thread through pipes, independently identified by ftrace markers. CR3 supplies an address-space identity, but cannot by itself prove process identity: shared-mm tasks, kernel borrowing and reuse complicate the interpretation. The selected cooperative registration associates an honest verified task with a raw CR3 online, while privilege selects kernel state and ambiguity remains unknown. No future offline scheduler information chooses prediction ownership.

## 7. What each isolation architecture controls

P0 is the legacy reference, preserving the original shared predictor code path. P0M adds separate kernel/unknown state while leaving A/B shared, making it the appropriate matched reference for user isolation. P1 destroys protected-user state on A/B transitions and uses generations to stop old predictions from repopulating the cleared bank. P2 retains two private half-entry banks under the full shared-user entry budget. P3 retains two full private banks to separate privacy from reduced per-domain geometry.

These choices trade state retention against relearning and storage. P1 can suffer even under low destructive sharing because useful history is repeatedly lost. P2 can suffer because its histories and tables are narrower, even if cross-domain table modification is eliminated. P3 can consume more logical storage without improving every finite pattern. P0-versus-P2 alone would confound these effects with K/U separation; the matched P0M comparisons avoid that particular ambiguity.

![Original-owner lifecycle](docs/figures/03_ownership.svg)
![Five conditional organizations](docs/figures/04_modes.svg)

Figures 3–4 interpretation: every banked prediction retains the bank that generated it. The mode diagram describes conditional-direction routing only. Shared BTB, RAS and indirect structures remain outside the guarantee, even in the full-private mode.

## 8. The stale-generation failure that P1 prevents

Consider an A prediction created before a temporal reset. Its saved histories refer to the previous user-bank generation. B becomes active and the bank is cleared. If A then resolves, restoring its saved history or updating its old counter would reintroduce A-derived state into the new generation. Merely checking the current owner at reset cannot prevent this delayed corruption. The saved generation must be checked at later speculative updates, correction, commit and squash.

The implementation suppresses stale writes but still releases terminal history, preserving both isolation semantics and lifetime accounting. First protected activation is distinct from a reset, and intervening kernel/unknown predictions do not themselves trigger protected-user clearing. Adversarial component cases establish stale rejection; the serialized operating-system handoff alone does not exercise every such hazard. Physical reset distribution and latency are not modeled, so the measured P1 cost is already an optimistic logical-reset experiment.

## 9. Storage comparisons and implementation realism

A full conditional bank requires 59,405 logical bits; a half bank 28,684. Their derivation counts direction counters, local-history entries and global history explicitly. Two half banks match the full bank's table-entry budget but use 2,037 fewer history bits because their histories narrow. Consequently the P2 label does not imply exact equal bit capacity, let alone equal physical SRAM area. P0M/P1/P2/P3 also include full K/U banks and common registration control, which must not disappear from a headline storage comparison.

Saved per-prediction routing tags and recovery snapshots are variable state and reported separately. Diagnostic maps and hashes are simulator bookkeeping, not proposed hardware. A physical design would additionally need banking muxes, decoders, update ports, wires, reset handling, timing closure and protection. Logical storage quantifies one architectural tradeoff; it is not a substitute for implementation synthesis.

![Persistent storage](docs/figures/05_storage.svg)

Figure 5 interpretation: kernel/unknown banks and registry control are included in persistent totals. The diagram does not scale a prediction latency or energy estimate from those bits.

## 10. Designing controlled work rather than trusting source intent

A is a compact same-outcome control intended to expose reset/relearning cost with little destructive pattern competition. B uses the same branch PCs with opposing domain outcomes, making local-history sharing concrete. C uses a history-sensitive recurrence whose behavior can depend on the difference between 13-bit and 12-bit global context. D has a 65,540-byte instruction body and 1,024 spaced branches, combining instruction pressure with verified BTB/local-history aliasing.

Each construction was checked through binary geometry and independent arithmetic outputs. A source loop that looks branchy may be optimized differently; a large code body can introduce target aliasing as well as cache capacity pressure. Actual measured turn instructions therefore accompany requested work units. The complete primary design keeps useful totals fixed while varying intervals and modes. This does not force equal overhead instructions, kernel interrupts or frontend event populations, all of which remain measured.

## 11. Four observed regimes, without a universal ranking

A shows clear short-interval reset sensitivity: P1's ROI excess over P0M shrinks from 5.1106% to 0.1068% across its interval range. B shows small private-state benefits at short and middle intervals, with aggregate control errors consistent with sharing sensitivity. Its long-interval interruption demonstrates why not every change with interval is learning. C has substantial geometry-dependent costs and nonmonotonic behavior even as intervals lengthen. D has heavy instruction miss pressure but nearly indistinguishable isolated/shared middle-interval ROI costs.

The matrix does not establish that one mode wins generally. Smaller P2 can occasionally outperform P3 because history width changes finite-pattern aliasing and learning. Reset can be less costly than reduced geometry on one condition and more costly on another. The reversed-polarity point checks a specific input dependence; the exact repeat checks deterministic replay. Neither provides a population confidence interval. All 66 accepted cases, including null and unfavorable outcomes, remain in the compact dataset.

![Interval sensitivity](docs/figures/07_intervals.svg)
![Control errors](docs/figures/08_errors.svg)
![Instruction-cache pressure](docs/figures/09_cache.svg)

Figures 7–9 use actual measured median user instructions per turn. The control-error axis includes target effects, and cache MPKI is system-wide. These figures do not claim direction-only or per-process causal attribution.

## 12. Why three execution scopes are necessary

A computation ROI is valuable for comparing the marked arithmetic, but it excludes user glue, scheduling and synchronization between bodies. The main interval retains those costs. End-to-end adds initialization, registration, warm-up and final handshake before evidence export. Treating these as interchangeable boundaries would answer different questions with the same label. The project consequently reports them separately and retains both native O3 cycles for IPC and elapsed simulated cycles for contiguous intervals.

Interrupts can occur within a marked body, and useful-work equality does not suppress them. In B's long case, kernel instructions and instruction misses inside the ROI explain why its cost cannot be reduced to branch learning. Outside-ROI subtraction can expose where an arithmetic interaction changes, but cannot identify a unique causal event. This distinction becomes central when Stage 3A's interaction changes sign between computation and main execution.

## 13. The replacement experiment and the denominator effect

Stage 3A chooses C and D middle-interval points as contrasting conditions, not as representatives of all programs. The native frequency-priority SRRIP configuration changes only L1I, with L1D/L2 fixed. C's misses fall by approximately 54–56% in both predictor modes. However, the shared-user ROI improves by 7,055 cycles and the isolated ROI by 5,260. The isolated-minus-shared difference grows, and its faster shared denominator makes relative overhead rise. Lower misses, faster execution and lower relative isolation overhead are three distinct objectives.

The measured miss-count contrast shrinks from 297 to 87, so a policy can reduce that contrast while increasing the ROI cycle interaction. Conditional-control MPKI is nearly unchanged, making a dramatic branch-accuracy improvement an unsupported explanation for the cache result. Retention and timing are plausible mechanisms, but there is no completed FS request-provenance analysis that establishes the marginal contribution of individual fills or victims. The project deliberately stops short of such causality.

## 14. What the exact interaction identity establishes

The four cells determine an exact difference-in-differences. It is a compact way to ask whether the isolated-minus-shared cost changes when replacement changes. Every baseline and normalization is scope-specific. C's +1,795 ROI interaction becomes −5,753 in main and −5,701 end-to-end; D's contrasts remain near zero. The sign reversal is a measured boundary-dependent result, not a failure of the identity or evidence that one of the boundaries is invalid.

No predictive regression is fitted from four new cases. The decomposition can reconstruct an observed cell exactly without predicting an unobserved workload. Similarly, dividing cycle savings by miss savings would mix latency overlap, frontend bottlenecks and synchronization effects into a number that is not an identified miss penalty. The correct contribution is the measured contrast with transparent controls and limitations.

## 15. What the proposed adaptive architecture addresses

C and D suggest that a controller should look beyond pressure alone. Candidate signals include committed-code reuse, refetch after eviction, fetch starvation and recovery activity, accumulated using original-owner information. The controller must use current/past online signals; final wrong-associated labels produced by offline analysis are not available at decision time. A slow epoch design with bounded state, minimum samples and hysteresis is a proposal for investigation, not a mechanism whose benefits were demonstrated here.

The isolation policy remains fixed while replacement behavior adapts. Relaxing predictor guarantees to improve a performance ratio would change the research objective. Controller metadata can itself introduce cross-domain influence, and switching rankings requires explicit metadata transition semantics. Parallel recency/RRPV state or cold initialization has a cost. Those issues require future implementation, security analysis and controlled evaluation; none is silently counted as completed work.

## 16. Engineering lessons and evidence preservation

Meaningful failures shaped the accepted method: startup ordering required a zero-tick callback before O3 takeover; KVM access required the correct non-root group context; payload preparation needed a boundary before O3; and export had to keep registered address spaces alive. Directed negative tests and failed initialization remain separate from accepted results. Preserving them prevents the final narrative from implying that workload intent or a normal exit always sufficed.

The clean repository is a submission snapshot, not the original development history or a complete raw-data archive. Source patches, simulator commit identifiers, executable fingerprints and compact results preserve the chain of evidence. Large traces, resources and checkpoints remain local; exact regeneration requires the documented environment and authorization. This separation makes the technical report reviewable without falsely claiming that a small repository contains every expensive artifact.

## 17. Conclusions answering the research questions

First, the project demonstrates that request-level speculative cache observation can be validated without changing the compared architectural executions, while explicitly retaining mixed and unknown coverage. The measured after-squash persistence and later committed reuse refute a simplistic equation between wrong-associated activity and uniformly harmful pollution. They do not establish avoidable-cycle cost.

Second, original-owner conditional-direction routing and generation-safe temporal reset are implemented and component/integration validated within the cooperative single-context contract. This is a substantive architectural result, but its scope excludes shared targets, returns, indirect state and general Linux task identity. Third, the complete controlled matrix shows that interval, sharing and history geometry create distinct regimes; no universal isolation penalty or capacity ranking follows.

Finally, the matched replacement pilot establishes that L1I replacement changes the measured predictor-isolation contrast and that its sign depends on execution scope. C benefits in absolute execution and instruction misses while relative ROI overhead increases; D shows that high miss pressure can coexist with negligible policy benefit. The supported conclusion is a controlled, boundary-aware interaction result. Representative applications, independent inputs, precise reset recovery, causal FS provenance, physical implementation costs and adaptive mitigation validation remain unresolved research objectives, not completed contributions.
