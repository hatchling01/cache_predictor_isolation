# Stage 2B — implemented ownership and isolation

## Key Findings, Insights and Implications

* Every prediction retains original owner/bank metadata through updates and recovery; current task identity cannot substitute for it.
* P1 generations prevent delayed pre-reset operations from contaminating the cleared bank.
* P0M is the matched user-isolation reference; P2 changes histories as well as entry allocation.
* Functional conditional-table validation is not physical hardware evidence or complete BTB/RAS/indirect/processor security.


## Actual organization

Scope: X86, one coupled-front-end hardware thread/core, cooperative A/B registration, nopti/nokaslr, no address-space reuse. BTB, RAS, indirect prediction, shared caches and LRU are unchanged. No pipeline serialization or physical reset latency was added.

| Mode | A bank | B bank | Kernel bank | Unknown bank | User geometry |
| --- | ---: | ---: | ---: | ---: | --- |
| P0 | 0 | 0 | 0 | 0 | Original legacy Tournament |
| P0M | 0 | 0 | 1 | 2 | One full bank |
| P1 | 0 | 0 | 1 | 2 | One full bank, generation-safe logical resets |
| P2 | 0 | 1 | 2 | 3 | Two half-entry banks |
| P3 | 0 | 1 | 2 | 3 | Two full banks |

Full geometry: 2,048 local counters, 2,048 local histories, 8,192 global counters and 8,192 choice counters; histories use 11 local bits and 13 global bits. Half geometry: 1,024 / 1,024 / 4,096 / 4,096 entries, with 10 local and 12 global bits. Every counter saturates between 0 and 3, initializes to zero and uses threshold 1. Kernel and unknown banks are full-size in P0M/P1/P2/P3.

Local history index is PC AND (history entries - 1), preserving instShiftAmt=0. Its low local-history bits index local counters. Global history independently indexes global and choice counters without PC XOR. Histories update speculatively; recovery restores the saved history then inserts the resolved direction; normal squash restores the saved pre-prediction histories. Commit trains saved-history-indexed counters. Unconditional branches also update global history and train global counters, as in the legacy implementation.

P0 keeps the legacy Tournament operations. Banked modes use the production isolation_core.hh implementation. Conditional lookup and the unconditional history-creation path both capture immutable owner, bank and generation. Later operations use that saved bank, not the active process. Hardware ThreadID is never replaced by a domain ID. Other conditional predictor classes retain a no-op setDomain interface.

P1 tracks the last protected domain separately from K/U. First protected activation does not reset. An A/B change resets every user counter and history, increments a 64-bit generation, and accounts for 59,405 affected logical bits. K/U activity does not itself reset the user bank. Stale speculate/recover operations do nothing to bank state; stale commit/squash also release their history. Generation exhaustion throws rather than wrapping. Resets are instantaneous logical operations: zero modeled reset cycles, no claim about a physical clearing circuit.

| Mode | User/shared bits | Kernel bits | Unknown bits | Persistent control bits | Persistent total bits |
| --- | ---: | ---: | ---: | ---: | ---: |
| P0 | 59,405 | 0 | 0 | 0 | 59,405 |
| P0M | 59,405 | 59,405 | 59,405 | 130 | 178,345 |
| P1 | 59,405 | 59,405 | 59,405 | 196 | 178,411 |
| P2 | 57,368 | 59,405 | 59,405 | 130 | 176,308 |
| P3 | 118,810 | 59,405 | 59,405 | 130 | 237,750 |

P0 counts its single all-domain bank once. P1 bank control is two bits for none/A/B and 64 generation bits. Non-P0 functional routing additionally requires 130 common registry bits: two fixed A/B slots, each storing raw CR3 (64 bits) and a valid bit; labels are implicit in the slot. The table includes this common control, while P0 classification remains audit-only. Additional saved routing tags require four logical bits per live banked prediction (two owner, two bank), plus 64 generation bits in P1; add these variable tags separately from persistent totals. Existing recovery snapshots remain separate. These are logical encodings, not C++ sizeof, physical area, packing or latency measurements. Transient audit maps, counters, hashes/write versions and mirrored ownership observations are simulator bookkeeping. Dormant legacy vectors in banked modes and the unused audit bank in P0 are not active modeled tables.

A full bank uses 59,405 bits; a half bank uses 28,684 bits. P2 matches P0M's user table-entry budget, but its narrower histories reduce user storage by 2,037 bits. Exact bit-capacity equivalence is not claimed.

The supported runner fixes the validated hardware/kernel configuration and rejects unknown mode/options. The predictor rejects different baseline geometry, counter widths, hardware thread counts or instruction shift. Functional ownership rejects multiple thread contexts; banked prediction without a captured coupled-front-end owner is rejected. All operations assert valid owner-to-bank routing. This does not establish support for edited/unvalidated OS or frontend configurations.

See reports/STAGE2B_REPORT.md, reports/STAGE2B_STATUS.json and results/processed/stage2b/isolation/ for actual verification outcomes and costs. No performance, full branch-predictor isolation or processor-security claim is made.


![Ownership lifecycle](../figures/03_ownership.svg)
![Five architectures](../figures/04_modes.svg)

Figures 3–4: immutable original-owner lifecycle and logical bank organizations; not physical SRAM layout. Cooperative registration associates verified A/B identities with CR3 before protected work. Privilege classifies kernel separately; PC/privilege disagreement is unknown. ThreadID is never a domain ID. Local-history index is `PC & (entries-1)`; global/choice indices are history-only.

```text
owner = classify(privilege, CR3, verified_registration)
if ambiguous: owner = UNKNOWN
bank = route(mode, owner)
if P1 and protected user changes:
    clear user counters/histories; generation += 1
saved = immutable(owner, bank, generation, pre_prediction_histories)
lookup and speculate using saved bank
train / correct / squash using original saved owner and indices
if P1 generation is stale: suppress writes, release on terminal action
```

Full-bank formula: `2*2048 + 11*2048 + 2*8192 + 2*8192 + 13 = 59405` bits. Half-bank formula: `2*1024 + 10*1024 + 2*4096 + 2*4096 + 12 = 28684`. Two halves match entry budget, not exact bits. Physical packing, ECC, decoder/mux/wire cost and clearing latency are not measured.

Production component verification counted 3,399 assertions, including 3,200 independent reference events, fixed-A/varying-B noninterference, full resets, stale-generation rejection, reverse squash and lifetime closure. Five integration cases validate outputs and 4,600 marked user instructions. P0 matches 43,184 non-host counters. Body cycles P0/P0M/P1/P2/P3: 5,273/5,353/6,744/5,478/5,526, correctness-run observations rather than representative performance.

The old 14 resets versus 11 direct scheduler switches remains qualified: registered-task projection gives 12, and an older baseline trace shows post-exit protected labels on PIE-range PCs, consistent with CR3 reuse. It is not the old P1 ledger; additional resets are not uniquely explained. Stage 2C avoids that export-time reuse by keeping both address spaces alive.

[Report](../../reports/STAGE2B_REPORT.md), [ownership contract](../execution_domain_ownership.md), [production core](../../patches/stage2b/isolation_core.hh), [patch](../../patches/stage2b/isolation/isolation.patch), [tests](../../tests/stage2b/test_isolation.py), [validation](../../results/processed/stage2b/isolation/).

## Detailed ownership and architecture investigation

### 1. Motivation and design objective

Functional isolation requires more than allocating two arrays. Every prediction must access the intended domain's history and counters, and every delayed update must return to the state that produced that prediction. A speculative branch can outlive kernel entry, a process switch or a temporal reset. If training instead follows the process active at resolution, apparently private banks can still receive another domain's updates. Stage 2B therefore treated online ownership and its complete speculative lifecycle as an acceptance gate before implementing the five organizations.

The implemented scope is conditional direction. It intentionally leaves target prediction, return prediction and indirect prediction unchanged so the experiment can study one state family with a matched baseline. That scope is a methodological advantage for attribution but a security limitation. The resulting mechanism must not be described as complete branch-predictor isolation or whole-processor timing noninterference.

### 2. Tournament prediction fundamentals

Let H be the local-history-table entry count and L the local-counter count. With the pinned instruction shift of zero, the local-history-table index is `PC & (H−1)`. The selected local history, masked to its configured width, indexes local direction counters. A separate per-thread global history indexes global and choice counters; the implementation does not XOR the PC into those indices. Two-bit counters range from zero to three and predict taken when greater than threshold one. Initial zero state therefore favors not-taken prediction.

The choice counter decides whether the local or global component supplies the direction. When the components disagree, commit-time outcome information adjusts the selector toward the component that was correct. Correctness is not simply whether the final direction matched: the local/global predictions and indices must be preserved for later training. Speculative history changes immediately reflect predicted outcomes, while saved pre-prediction histories support correction and reverse squash. Unconditional branches also contribute to global history and train the relevant global path, preserving legacy behavior.

### 3. Problems inherited from full-system feasibility

Stage 2A independently knew which guest PID ran at work markers, but that information was not an online predictor identity source. ThreadID was constant on the single core and ExecAsid was uninformative. CR3 distinguished observed address spaces without naming their processes. Kernel execution could borrow a user translation root. Furthermore, architectural privilege and a speculative predicted PC could disagree around boundary behavior. These issues required explicit kernel and unknown states rather than assigning everything to whichever protected process most recently ran.

### 4. Ownership alternatives considered

The lower-cost option was CR3 plus privilege corroborated by scheduler evidence. It still lacked a trustworthy mapping from both address spaces to process identities. Explicit guest registration could supply that mapping through an existing work marker and avoid kernel type-layout assumptions. A kernel `current_task` observation point was identified as a possible alternative, but it required independently verified task-structure offsets. The kernel lacked the needed DWARF/BTF type information; a matching debug-package investigation remained deferred. Guessing offsets or treating every CR3 write as a switch was rejected.

### 5. Selected online ownership contract

The selected mechanism is guest-assisted registration. A non-speculative workbegin operation associates the caller's current raw CR3 with protected A or B. Independent ftrace and printed PID evidence validate the honest cooperative caller at the registration boundary. The predictor itself does not read PID or consult future scheduler records. Conflicting claims, a second address space claiming an existing protected identity, and unsupported contexts are rejected. Before registration, user predictions remain unknown and are never retroactively relabeled.

Privilege selects kernel ownership independently of a borrowed mm. In the validated low-user/high-kernel mapping, a PC/privilege disagreement is an ambiguity filter that chooses unknown; PC alone never grants protected or kernel identity. Exec, shared-mm threads, address reuse, KPTI, multicore and untrusted registration remain outside the contract. This is deliberately narrower than general Linux identity tracking, and the experiment's later held-alive protocol respects that restriction.

### 6. Functional implementation architecture

BAC captures the owner before conditional lookup in the coupled frontend. BPU history retains a const owner; banked Tournament history additionally retains owner, bank, generation and recovery snapshots. The unconditional history-creation path performs the same capture. Later operations use those fields rather than the current ThreadContext or an observer side table whose terminal entry may already have been erased. Logging controls select observation only; functional registration/classification does not disappear when logging is disabled.

```text
capture original owner before predictor lookup
validate mode and owner-to-bank routing
save original bank and pre-prediction local/global histories
predict and speculatively advance that bank
on resolve/commit/squash:
    validate saved routing
    operate on saved history, bank and generation
    release terminal history exactly once
```

### 7. P0 — legacy shared reference

P0 preserves the legacy Tournament operations and one all-domain state bank. Lookup, speculative updates, commit training and recovery use the original implementation rather than reimplementing the baseline through a potentially different banking path. Switching does not reset or select protected tables. Its 59,405 logical bits therefore include one bank only; classification is audit information, not additional functional routing control. Its advantage is continuity with the validated simulator reference; its disadvantage is intentional sharing among users, kernel and unknown activity.

The key invariant is equivalence to the accepted baseline, not isolation. Integration matched 43,184 non-host marker counters and identical aggregate observation accounting. Conceptually, its policy is simply `predict/train/recover in legacy shared state`. P0 is essential for measuring the effect of introducing the banked infrastructure and K/U separation, but it is not the matched user-isolation control when those facilities are already present.

### 8. P0M — matched shared-user control

P0M routes A and B to one full user bank, kernel to a full K bank and unknown to a full U bank. Lookup captures the chosen bank; training and recovery return to that captured state even after a domain change. No A/B switch resets the shared user history. Its pseudocode is `bank = user_shared if owner in {A,B}, else K or U; retain bank in history`. The correctness invariant is shared user behavior plus strict K/U separation and original-bank lifecycle routing.

This mode controls for classification and non-user separation when comparing P1/P2/P3. Without it, a P0-to-P2 difference could combine conditional-table isolation with removing kernel interference. P0M's 178,345 persistent bits are substantially above P0 because the accounting includes two additional full banks and the common registry. Its deliberate weakness is A/B interference; a production-core test demonstrates B activity can change a held-fixed A prediction from zero to one.

### 9. P1 — temporal reset and generations

P1 uses the same bank allocation as P0M but logically clears user counters and histories when the protected owner changes between A and B. Kernel/unknown intervals do not themselves reset that bank or erase the remembered last protected user. First activation initializes identity without counting a reset. Lookup then saves the resulting generation with its bank and history snapshots. P1's motivation is temporal separation without duplicating the full protected-user state, at the cost of losing useful learned history on reentry.

A reset creates a subtle stale-update hazard. Suppose an A prediction saves history from generation g, the bank resets for B at g+1, and A later recovers or commits. Restoring A's old history would repopulate B's freshly reset state; training A's counter would violate the intended temporal boundary. The implementation therefore checks generation before every relevant speculative, correction and terminal operation. Stale writes are suppressed; stale commit/squash still release their record. Generation exhaustion throws rather than wrapping into a potentially matching old tag.

```text
if protected_owner differs from last_protected:
    reset user counters and histories
    increment generation; remember protected_owner
saved_generation = generation
later operation:
    if saved_generation != bank.generation:
        do not write counters or histories
        if terminal: release saved record
    else: perform original-owner operation
```

P1 retains 178,411 persistent bits, including two-bit last-protected state and a 64-bit generation in addition to common control. Each live history needs its saved generation. These logical resets are instantaneous; no physical clear cycles or energy are modeled. Adversarial component checks, rather than the serializing OS workload alone, establish stale rejection.

### 10. P2 — fixed-entry-budget partitioning

P2 provides separate half-entry A/B banks and full K/U banks. Lookup selects the original owner's private bank; speculative updates, training and recovery never switch banks afterward. A/B transitions select retained state rather than resetting it. Conceptually, `bank = {A:0, B:1, K:2, U:3}[owner]`, with bank and history immutable for the prediction. The invariant is that changing B activity cannot change a held-fixed A state trajectory through protected-table routing.

The user entry budget matches one full P0M bank across two halves, but the local/global histories narrow from 11/13 to 10/12 bits. That changes information and aliasing, not just physical entry allocation. Persistent total is 176,308 bits. P2's advantage is retained private state at a constrained user-entry budget; its disadvantage is reduced per-domain capacity/history. Component tests vary B activity over zero, one and seven while checking identical A decisions and full logical-state trajectories. Private reentry checks distinguish legitimate delayed original-owner writes from unintended cross-domain modification.

### 11. P3 — full private capacity

P3 uses the same owner routing and immutable lifecycle as P2 but gives each user a full-size bank. A/B switches preserve both histories and all counters. This makes P2-versus-P3 a capacity/history-geometry contrast under the same domain-routing structure. Its 237,750 persistent bits are the largest modeled organization. It avoids P1 relearning and P2's half geometry, but requires greater logical storage and still does not isolate targets, returns, indirect prediction or caches. Component noninterference and retained reentry checks pass under the same adversarial structure as P2.

### 12. Experimental design and validation hierarchy

Component tests exercise the production core against a sparse independent reference before full-system integration. The reference covers 640 events per mode, 3,200 total, checking decisions and complete logical-state hashes. Saturation, boundary indexing, conditional/unconditional updates, nested reverse squash, original-bank recovery/commit, private retention, K/U separation and lifetime closure are explicit cases. The final suite counts 3,399 assertions; logging-enabled/disabled ownership checks are separate evidence. All five modes were then compiled together in one coordinated incremental simulator build and restored serially from the same checkpoint.

The full-system cases validate arithmetic, scheduler-correlated registrations, generated configuration, native observation accounting and routing. All complete the expected 4,600 marked user instructions. P0 equivalence has a stronger requirement than the isolated modes: P0 must match the baseline, while isolation modes may legitimately change speculation and cycles. Outstanding predictions at final exit are censored rather than silently considered committed or leaked.

### 13. Storage derivation and implementation costs

For a full bank, local counters require 2×2,048=4,096 bits; local histories 11×2,048=22,528; global counters and choice counters each require 2×8,192=16,384; global history adds 13. Their sum is 59,405. A half bank uses 2,048 counter bits, 10,240 local-history bits, two 8,192-bit counter tables and 12 global-history bits: 28,684. Two halves total 57,368, which is 2,037 below the full user bank because history widths changed.

The 130 common registry bits represent two fixed 64-bit CR3 slots and two valid bits; labels are implicit. Persistent totals exclude diagnostic maps, hashes, dormant implementation vectors and per-live recovery snapshots. Four extra routing bits encode saved owner/bank, with another 64 in P1. These are logical storage calculations, not C++ object size or a synthesized circuit. Decoder delay, banking muxes, reset distribution, ECC, packing and power remain unmeasured.

### 14. Unexpected results and limitations

Integration body cycles are correctness observations, not performance conclusions. P2 can be faster than P3 even in short tests; more history is not guaranteed to help every finite pattern. P1's fourteen historical resets differ from eleven direct scheduler switches, and later post-exit CR3-reuse evidence qualifies that whole-envelope interpretation. A registered-task projection is not the missing prediction-domain ledger. Neither zero routing violations nor roughly 96% known prediction coverage means every event has protected ownership: initialization and boundary ambiguity explicitly remain unknown.

### 15. Lessons informing characterization

Once functional correctness was established, performance needed longer useful intervals, equal completed work and a matched shared-user reference. Otherwise short user bodies and kernel/synchronization work could dominate the comparison. P1 required separate reset counts rather than substituting scheduler switches. P2/P3 required explicit geometry accounting. These lessons led to the controlled Stage 2C matrix and its three execution boundaries rather than immediate real-application performance claims.

### 16. Reproduction and source navigation

The [production core](../../patches/stage2b/isolation_core.hh), [saved patch](../../patches/stage2b/isolation/isolation.patch), [ownership implementation](../../patches/stage2b/ownership_observer.hh), [component tests](../../tests/stage2b/test_isolation.py), [ownership contract](../execution_domain_ownership.md) and [historical report](../../reports/STAGE2B_REPORT.md) preserve the actual mechanism. Simulator commit and executable fingerprints identify the accepted source/build. No component test, compilation or full-system validation was repeated for this expansion; unsupported OS/frontend configurations remain explicitly unsupported.
