# Stage 1 — speculative cache instrumentation

## Key Findings, Insights and Implications

* Accepted fetch work can outlive recovery: the conservative subset has 175 fills and 51 evictions after matching squash.
* Later committed hits show that bad-associated origin and eventual utility differ; they do not identify net benefit.
* Explicit mixed/unknown categories and 93.9458% coverage bound the claim rather than manufacture exclusive wrong-path certainty.
* Unfiltered replay validates the observed stream; it is not a causal filtered-cache counterfactual.


**Validated request-level association, not causal pollution.** Aggregate counters cannot identify which predictions preceded a request or whether its instruction consumers eventually retired. Stable request/clone-parent IDs connect fetch ancestry to branch prediction, resolution, recovery, commit and discard. The observer records cache commands, MSHR allocation/merge, accepted lower transactions, fills, invalid allocations, valid evictions, invalidations and replacement touches/resets. Off/aggregate/trace modes separate equivalence, broad measurement and expensive provenance.

![Observed lifecycle](../figures/02_instrumentation.svg)

Figure 2: conceptual source-grounded lifecycle. Categories are no relevant ancestry, confirmed, wrong-associated, mixed and unknown. Mixed retired/discarded consumers stay mixed; pending/ambiguous origins stay unknown. Merges do not establish exclusive wrong-path bytes. ROI resets preserve resident state and outstanding requests; crossing origins remain explicit.

The baseline branch trace has 6,496,103 events, 519,448 virtual fetch creations and 519,423 L1I accesses. Predictions/resolutions/committed/discarded populations are 519,132 / 410,422 / 383,617 / 135,514. Mean paired prediction-resolution latency is 3,659.067338 ticks (10.988 cycles), with 79.0593% pairing coverage. L1I provenance coverage is 93.9458%, leaving 6.0542% mixed/unknown.

**Measured:** 195 wrong-associated L1I fills, 58 valid evictions and 126,645 metadata touches. A conservative nonmerged subset contains 175 fills and 51 evictions after matching fetch squash. Later committed requests hit those resident allocations 8,643 times on 92 unique lines; one first later miss targets a previously wrong-associated victim. This demonstrates association, lifetime and reuse, not avoidable misses or a causal cycle penalty.

Validation includes independent unfiltered timestamp-LRU replay, 342 native accounting checks, 495 event partitions, 90 metadata partitions and 16 lossless trace checks. Twelve original/off/aggregate/trace comparisons match outputs/non-host counters. Eight component tests and directed A–F plus corrected G/H-v2 pass; original G/H negatives remain preserved. Branch host times original/off/aggregate/trace: 4.404 / 4.387 / 4.757 / 29.873 s, single trials, not confidence intervals.

| Whole-program application | Instructions | Cycles | IPC | Branch MPKI | L1I / L1D / L2 MPKI |
|---|---:|---:|---:|---:|---|
| Dijkstra | 48,924,484 | 30,006,142 | 1.63048 | 1.13804 | 0.0232195 / 1.13863 / 0.0583348 |
| Patricia | 69,555,915 | 63,951,859 | 1.08763 | 6.50071 | 15.2438 / 0.951925 / 0.312439 |
| qsort | 14,949,628 | 19,448,432 | 0.76868 | 6.65695 | 0.0773932 / 31.5293 / 5.5386 |

Independent native outputs pass. Patricia has 1,060,298 L1I misses and 1,033,368 valid evictions. These are application feasibility baselines, **not application isolation–replacement experiments**.

[Report](../../reports/STAGE1_REPORT.md), [source manifest](../../patches/stage1/current.json), [lifecycle map](../microarchitectural_event_lifecycle.md), [ROI semantics](../roi_methodology.md), [provenance](../speculative_provenance.md), [commands](../STAGE1_README.md), [compact data](../data/stage1.csv).

## Detailed instrumentation investigation

### 1. Motivation and research objective

Stage 0 demonstrated correct execution and meaningful cache sensitivity, but it could not connect a cache event to speculative control flow. A native miss counter says that an access missed; it does not say which unresolved branch preceded the request, whether recovery happened before the response, or whether any instruction served by that line eventually retired. Stage 1 therefore asked whether those relationships could be observed without changing the architecture being measured. The objective was an auditable observation mechanism with known coverage, not a label that automatically turns every speculative fetch into harmful pollution.

The observer had to preserve the original benchmark's execution while adding enough identifiers to reconstruct lifetimes. That requirement made architectural equivalence a prerequisite rather than a final cosmetic test. It also meant that attribution failure had to be visible: unknown and mixed records are scientifically preferable to forcing an apparently complete wrong-path classification whose assumptions cannot be checked.

### 2. Relevant architectural lifetimes

A dynamic prediction is not the same object as a retired branch instruction. Predictions can be discarded before execution, resolve before their histories commit, or remain pending at the simulation endpoint. Fetch requests have another lifetime: a virtual request can be created before it reaches a cache, become an accepted cache access, merge with another miss, and finish after the originating speculative instructions are squashed. Packets may share a Request or refer to cloned Requests. These distinctions determine which identifiers must remain stable and which counts should reconcile.

The instruction side adds another complication. X86 instructions have variable length and may cross a 64-byte boundary; decoded micro-operations are not one-to-one with architectural instructions. A fetch buffer can contain useful and eventually discarded consumers together. A line allocated by a request associated with a bad branch can later serve committed instructions. The implementation therefore records ancestry, consumer outcome and physical-line residency separately rather than pretending that one final bit captures all three.

### 3. Problems inherited from the baseline

The baseline supplied reliable native counters but no exclusive branch-to-cache causality. It also used whole-program measurements containing initialization and libc. Stage 1 needed both unchanged whole-program equivalence runs and explicit marked kernels with warm-up. Comparing a newly marked program directly against an unmarked baseline would otherwise mix observation effects with changed instruction populations. The observer additionally needed to respect classic cache command classes: not every protocol command belongs to the native demand/prefetch hit/miss totals.

### 4. Alternatives and rejected shortcuts

One shortcut would classify all requests issued before a branch resolves as wrong-path. That is invalid because most speculative execution becomes correct committed work. Another would discard every request whose instructions are squashed, ignoring useful bytes, shared buffers or merged transactions. A third would attribute every fill after recovery to the currently executing path, forgetting that an older request may already have been accepted. The selected design avoids each shortcut by retaining creation ancestry and later outcomes, then reporting ambiguity rather than manufacturing exclusive ownership.

A filtered shadow cache might appear to estimate what would happen without wrong-associated requests. This stage did not use that counterfactual as validation. Removing requests can change timing, merging and execution, so an offline filtered stream is not automatically a valid alternative processor run. The independent replay instead sees the identical unfiltered event stream and checks actual placement and timestamp updates.

### 5. Rationale for observer placement

Prediction creation, execution resolution, recovery and retirement are observed at their existing source pathways. Request extensions carry stable identities through the memory system, while cache/tag hooks expose allocation, victim and metadata operations at the point they occur. This distributes observation across the real lifecycle rather than relying on one late summary hook. Read-only metadata snapshots avoid changing replacement decisions. Exact host-side ROI markers separate same-tick events using event order without adding a new simulated delay.

### 6. Methodology and instrumentation modes

Off mode provides the instrumented executable's architectural reference with detailed recording disabled. Aggregate mode counts events with substantially lower storage cost. Trace mode emits the identity and ordering evidence needed for ancestry, consumer and replay validation. Each mode serves a different question; an aggregate counter cannot be interpreted as if the trace-only join had been performed. The stage records their host costs separately and does not use host overhead as a simulated performance result.

Directed workloads execute deterministic initialization and warm-up, then workbegin, a measured kernel, workend and output checking. Initial, ROI and termination dumps remain separate. Counter reset does not flush caches, histories, outstanding MSHRs or speculative instructions. The trace spans the whole run so a request created before the ROI can still be linked to its fill inside the ROI and its eventual consumers afterward. This avoids the common error of selecting origins and effects with inconsistent boundaries.

### 7. Implementation architecture

At virtual fetch creation, the observer snapshots relevant unresolved predictions and resolved bad predictions awaiting recovery. Correctly resolved branches leave that relevant set; commit/discard accounting is separate. An empty snapshot means no observed relevant unresolved ancestry at that creation point. It is not a certificate that all bytes are non-speculative, especially if another branch is discovered later inside the same buffer.

Every observed Request has an ID. A clone receives a new child ID with a parent link, whereas Packets sharing a Request preserve its ID. Cache-level transactions can then be connected back to fetch origins without pretending that every packet is a new instruction request. MSHR allocation and merge records preserve all observed participants of a block transaction. A single fill can serve several targets; event reconciliation must not manufacture one physical fill per target.

Accepted fetch-buffer identity supports association of decoded consumers with their first and last instruction lines. Missing buffer identity, unavailable instruction length, internal ROM micro-operations and incomplete associations remain ambiguous. Final consumer counts distinguish retired, discarded and pending associations. These are observer association counts, not replacements for architectural instruction counts.

### 8. Classification algorithm and event accounting

```text
for each finalized observed fetch origin:
    retain its recorded branch ancestry and consumer outcomes
    if useful and discarded consumers coexist: classify MIXED
    elif mapping is ambiguous or consumers remain pending: classify UNKNOWN
    elif a recorded ancestor is bad and no retired consumer is recorded:
        classify WRONG_ASSOCIATED
    elif no relevant ancestry was recorded and outcomes do not contradict it:
        classify NO_ANCESTRY
    elif all recorded ancestors resolve and commit consistently:
        classify CONFIRMED
    else: classify UNKNOWN
for an effect with merged origins:
    preserve mixed/unknown contributors; do not claim exclusive bad-path origin
```

The precise model implementation is authoritative where categories overlap. A bad-associated origin with useful retired consumers is mixed, not exclusively wrong-associated. Timing relative to resolution uses the actual execution-resolution event of an observed bad ancestor and event IDs for same-tick ordering. Missing resolution remains unobserved; recovery time is not silently substituted. A stricter after-squash analysis additionally requires a matching actual fetch-squash boundary and excludes merged/unknown origins.

### 9. Directed and application experimental design

The stage completed thirty successful simulations and retained one failed enabled Hello probe. Equivalence experiments use four Stage 0 branch/cache workloads across original, off, aggregate and trace variants. Directed cases separate predictable from difficult branches, distinct placed paths, instruction footprint, conflict pressure, speculative hits and nested/reuse behavior. Applications add whole-program feasibility for Dijkstra, Patricia and qsort, with independent native output validators and preserved source/input fingerprints.

The original G/H directed cases did not establish their stricter intended ancestry/reuse behavior. Instead of relabeling those negative results, version 2 introduced a dependent load chain and aligned assembly conditionals. The accepted directed suite combines A–F with G/H-v2; the original validator intentionally retains its negative checks. This distinction is important because a program's intended pattern is not itself evidence that the microarchitectural event occurred.

### 10. Independent correctness criteria

Twelve original/off/aggregate/trace comparisons match complete selected non-host counters and outputs. The branch comparisons include 1,700 counters. A corrected Hello probe matches 1,702 comparable counters. These checks address whether observation changes architectural execution; they do not establish that every attribution category is complete.

The accounting layer checks 342 native identities, 495 exhaustive event partitions and 90 metadata partitions. Request identities, parent ordering, fetch completions, MSHR participants and branch lifecycle populations reconcile independently. Fifteen successful detailed traces pass aggregate reconciliation and unfiltered timestamp-LRU replay. The replay maintains resident set/way state, invalidations and last-touch timestamps, then compares actual victims and metadata values. Sixteen trace archives, including the failed partial probe, pass compressed/decompressed hash verification. Eight Python component tests exercise the model independently of full simulator execution.

### 11. Quantitative branch and cache results

The whole-program branch trace distinguishes 519,132 predictions from 410,422 execution resolutions and 383,617 committed branches. There are 135,514 discarded predictions and one pending prediction. Maximum observed unresolved branches is 27. The 79.0593% resolution-pair coverage is a denominator statement, not an accuracy rate: some predictions never execute or remain incomplete. Mean paired latency is 10.988 cycles, while committed-pair mean is 11.263 cycles; these differently selected populations should not be merged.

L1I precise-associated coverage is 93.9458%; mixed/unknown evidence remains visible. Directed ROI coverage ranges from 87.3255% to 99.8775%. The observer measures 195 wrong-associated fill calls and 58 valid evictions in the branch trace, with conservative post-squash subsets of 175 fills and 51 evictions. It also records 126,645 wrong-associated touch operations, separating timestamp changes from same-value writes. Counting touches alone would otherwise exaggerate effective state changes.

### 12. Interpretation of reuse and application diversity

Later committed requests hit 8,643 times on 92 unique physical lines while observed wrong-associated allocations remain resident. This challenges the simplistic idea that all such allocations are useless. It does not prove that bringing the lines early was beneficial overall: the allocation could also have displaced something useful, consumed bandwidth or changed timing. One first later miss targets an observed wrong-associated victim, but association with a victim is not proof that the miss would be avoidable in a different execution. Both potentially useful reuse and potentially harmful displacement belong in the evidence.

Patricia's 1,060,298 L1I misses and 1,033,368 valid evictions show much stronger instruction-side pressure than Dijkstra. qsort has comparatively high data-cache and branch MPKI. Whole-run distinct committed code footprints are 784, 810 and 1,067 lines for qsort, Dijkstra and Patricia; these unique counts are not temporal working sets. The application table supports workload characterization, not a causal correlation between branch errors and cache pollution.

### 13. Meaningful failures and overhead

The first enabled Hello probe failed because an instruction-size query was not initialized in the relevant PC state. A safe X86 accessor corrected the observation path before accepted runs. The failed directory is retained rather than treated as a partial successful sample. Shell quoting, obsolete application headers and zero-suppressed native statistics also required documented corrections. The Patricia source redistribution limitation in the clean snapshot is separate from its validated historical execution; its source/input provenance remains recorded.

On the branch workload, aggregate observation took 4.757 host seconds versus 4.404 for the reference, while detailed trace took 29.873. These single trials demonstrate practical recording cost, not statistical overhead estimates. Sixteen gzip traces occupy 588,902,158 bytes from 5,170,921,787 raw bytes. They remain outside the clean repository. Expensive trace joins were not repeated for documentation.

### 14. Scientific limitations

Request-level ancestry does not identify every byte's exclusive path, and secondary-cache transformations complicate complete effect provenance. Merging, shared buffers, pending consumers, later-discovered branches and unrelated squashes constrain classification. No multicore or operating-system security domain is established here. Unfiltered replay validates the observed stream only. Neither category coverage nor a normal exit licenses claims about avoidable misses, causal cycle costs, security isolation or a universal replacement-policy ranking.

### 15. Lessons informing later stages

The implementation showed that issued cache requests can outlive control recovery and that original context must survive delayed completion. That lifetime lesson carries directly into immutable prediction ownership in Stage 2B. The application study established diversity but also the cost of detailed trace storage. Later experiments consequently use aggregate instrumentation broadly and reserve detailed attribution for a separately validated scope. Finally, actual process identity cannot be inferred from a hardware thread field, motivating full-system Linux feasibility rather than an artificial SE switch.

### 16. Reproduction and source navigation

The [event lifecycle](../microarchitectural_event_lifecycle.md), [provenance rules](../speculative_provenance.md), [ROI method](../roi_methodology.md), [instrumentation design](../instrumentation_design.md) and [original report](../../reports/STAGE1_REPORT.md) provide complementary implementation contracts. [Final patch provenance](../../patches/stage1/current.json) identifies the complete accepted source modification; initial generator scripts alone are not the final implementation. [Historical commands](../STAGE1_README.md) distinguish original negative tests from accepted corrected tests. The figures and compact application data already present in the repository remain unchanged.

### Directed evidence: what the individual cases established

A and B separate predictable and difficult conditionals: their marked regions record 43 and 4,127 mispredictions. C observes distinct placed paths rather than assuming source functions imply distinct fetch behavior. D requests 1,024 instruction lines, exceeding L1I's 512-line capacity, and records 12,319 native instruction misses. E produces 1,024 valid set-zero evictions using aligned conflict functions. F records 157 wrong-associated ROI L1I accesses, all hits; zero new misses plainly does not mean zero speculative interaction with replacement state.

Corrected G-v2 observes both intended conditional ancestors concurrently, up to twelve unresolved branches and 510 controlled recoveries. H-v2 observes both ancestors, up to six unresolved branches, 505 controlled recoveries and 768 useful reuse requests after recovery. Independent expected checksums are 3104 and 14016. These details distinguish demonstrated mechanisms from workload intent. The original G/H negatives remain meaningful because they show why an apparently suitable source pattern could fail the intended microarchitectural test.

The ROI-boundary check supplies another concrete safeguard: A retains 458 resident L1I lines across the start reset and 459 across the end reset. Two accepted fetches cross the start, one crosses the end, and two unresolved branches cross the start. One ROI fill originates before the ROI. Counter reset therefore cannot be modeled analytically as a fresh empty cache, nor can effects be discarded solely because their origins fall outside the measured interval.
