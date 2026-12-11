# Stage 2B — implemented ownership and isolation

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
