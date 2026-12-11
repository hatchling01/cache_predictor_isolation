# Evidence-driven architectural interpretation

**Interpretation, not additional experiments.** Predictor choices alter fetch paths, timing and request interleaving. Cache hit touches alter future victim order; accepted misses can fill/evict after recovery. Event ancestry and future usefulness are different properties. This permits interaction even when predictor and cache metadata are physically distinct.

A highlights relearning/reset and switching overhead; P1's zero modeled physical reset latency is optimistic. B opposing shared-PC patterns are consistent with destructive conditional sharing; private-state gains in aggregate control errors do not independently separate direction from target errors. C exposes history geometry: halving entries also narrows history and changes aliasing/learning, so smaller banks can occasionally win. D combines 65,540-byte code, 1,024 branches and severe BTB/history index sharing; high pressure need not provide reusable lines that another policy can retain.

Stage 3A C reduces L1I misses and both absolute ROI times while increasing relative isolation overhead. Minimizing misses is not equivalent to minimizing that ratio. D's null result must be preserved, not promoted to a successful mitigation. Rankings depend on pattern, interval, geometry and execution scope.

![Logical storage](../figures/05_storage.svg)

Figure 5: persistent conditional-predictor bits including kernel/unknown banks and registry control. P0 is counted once. Variable saved routing/recovery tags are separate. These are logical encodings, not SRAM area, energy or timing closure.

Shared caches, BTB/RAS/indirect state and scheduling remain possible channels. Conditional-table noninterference is not whole-core timing noninterference or Spectre immunity. Ownership labels are not general Linux security principals. Proposed adaptation must retain the selected isolation guarantee rather than trade it for speed.

[Isolation architecture](../stage2b/README.md), [exact model](../interaction_model/README.md), [proposed controller](../mitigation_design/README.md), [limits](../limitations/README.md).
