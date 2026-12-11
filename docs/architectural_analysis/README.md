# Evidence-driven architectural interpretation

**Interpretation, not additional experiments.** Predictor choices alter fetch paths, timing and request interleaving. Cache hit touches alter future victim order; accepted misses can fill/evict after recovery. Event ancestry and future usefulness are different properties. This permits interaction even when predictor and cache metadata are physically distinct.

A highlights relearning/reset and switching overhead; P1's zero modeled physical reset latency is optimistic. B opposing shared-PC patterns are consistent with destructive conditional sharing; private-state gains in aggregate control errors do not independently separate direction from target errors. C exposes history geometry: halving entries also narrows history and changes aliasing/learning, so smaller banks can occasionally win. D combines 65,540-byte code, 1,024 branches and severe BTB/history index sharing; high pressure need not provide reusable lines that another policy can retain.

Stage 3A C reduces L1I misses and both absolute ROI times while increasing relative isolation overhead. Minimizing misses is not equivalent to minimizing that ratio. D's null result must be preserved, not promoted to a successful mitigation. Rankings depend on pattern, interval, geometry and execution scope.

![Logical storage](../figures/05_storage.svg)

Figure 5: persistent conditional-predictor bits including kernel/unknown banks and registry control. P0 is counted once. Variable saved routing/recovery tags are separate. These are logical encodings, not SRAM area, energy or timing closure.

Shared caches, BTB/RAS/indirect state and scheduling remain possible channels. Conditional-table noninterference is not whole-core timing noninterference or Spectre immunity. Ownership labels are not general Linux security principals. Proposed adaptation must retain the selected isolation guarantee rather than trade it for speed.

[Isolation architecture](../stage2b/README.md), [exact model](../interaction_model/README.md), [proposed controller](../mitigation_design/README.md), [limits](../limitations/README.md).

## Interpreting mechanism evidence without a causal shortcut

The strongest architectural inference comes from matching the question to the evidence population. Component tests show that varying B cannot alter held-fixed A conditional state in P2/P3. They do not establish that A's cache timing is independent of B. The full-system scheduler evidence shows real Linux task transitions, but does not supply general task identity through exec, mm sharing or address reuse. Request ancestry shows that an accepted transaction can survive recovery, but does not say that every allocated byte is exclusively wrong-path. Each distinction prevents a functional success from being promoted into a broader security or performance claim.

The five organizations also separate costs that are often collapsed into one isolation label. Temporal reset removes inter-domain table retention, but destroys useful intra-domain learning and requires protection against old generations. Partitioning preserves private history but reduces each domain's entry/history budget. Full duplication preserves capacity but consumes more storage. Kernel/unknown separation changes the environment of user prediction independently of protected-table privacy. P0M is therefore an experimental control with a specific purpose, not an additional security guarantee to be treated as equivalent to P0.

## Why the cache outcome is not determined by branch MPKI

Prediction errors change request timing and path selection, but cache utility depends on reuse and placement. A request associated with a bad branch may bring a line later used by committed instructions; a correct-path request may stream through a line with no useful future reuse. A hit can change replacement priority, and an MSHR merge can mix consumers from different origins. Counts of branches, accesses, fills and replacements thus answer different questions. A direct multiplication of branch MPKI by a nominal penalty omits recovery overlap and frontend backpressure; division of cycle gains by miss reductions is equally insufficient for causal cost.

Stage 3A's C result is particularly informative because large miss reductions occur with nearly unchanged conditional-control errors. The data are consistent with policy-dependent retention and timing rather than a large new improvement in branch accuracy. D's near-null response suggests that high pressure can leave little retention leverage, but the experiment does not separate streaming, conflicts and target aliases causally. This is why the proposed controller uses candidate reuse and starvation signals rather than a rule that switches policy whenever miss rate is high.

## Implications for a physical design

Logical bit accounting is necessary but incomplete. A banked implementation needs access selection and update bandwidth, while saved ownership must be carried through outstanding prediction records. P1 must distribute reset/generation semantics without allowing delayed writes into the new epoch. A real implementation might clear arrays, use epochs or choose another mechanism, each with timing, area and energy consequences. The simulator's instantaneous logical reset does not establish which choice is feasible. Likewise, two half tables with narrower history are not physically or informationally identical to one full table merely because entry counts add up.

These caveats do not invalidate the controlled contrasts. They define what the measured model represents: functional conditional-state organizations at pinned geometry and modeled timing. Extrapolating to a physical processor requires separate implementation evidence. Generalizing to applications requires new controlled inputs and boundaries, not rebranding the existing feasibility baselines.
