# Scientific scope and unresolved questions

Established: reproducible X86 baseline; SE request-level ancestry with explicit mixed/unknowns; real FS scheduling; cooperative online ownership and generation-safe conditional banking; 66 aggregate cases; four matched SRRIP comparisons and six exact interaction identities.

Not established:

* General Linux isolation: two trusted registered processes, one coupled thread, nopti/nokaslr, no address reuse; shared-mm/KPTI/exec/multicore are unsupported.
* Complete predictor isolation: BTB, RAS and indirect state remain shared, as do caches/TLBs and scheduling.
* Physical reset cost: P1 has no clearing latency/energy/area model.
* Detailed FS causal wrong-path attribution or exact first-instruction-after-reset recovery: planned traces were deferred; Stage 1 SE provenance cannot replace them.
* Application interaction results: Dijkstra/Patricia/qsort are baseline feasibility only. Stage 3A has controlled C/D, one input each, two modes and one alternative policy.
* Independent statistical replication/confidence intervals: deterministic replay is not a sample population.
* Per-process cache cost: counters are system-wide and can include interrupts; conditional-control errors include target effects.
* Predictive regression or causal per-miss penalties: four new cases establish exact contrasts, not such models.
* Adaptive mitigation effectiveness: proposed only.

Later post-exit CR3-reuse evidence qualifies the old Stage 2B whole-envelope 14-reset interpretation. The original report remains historical evidence; no complete P1 ledger is invented. Stage 2C holds both processes alive. Deferred stages are not completed.

**Clean release:** The original development repository and complete history remain preserved locally. This separate clean repository is the final technical submission snapshot extracted from the verified evidence archive; it contains no original development Git objects. Provenance is retained through source patches, original simulator commit identifiers, executable fingerprints and evidence manifests. Large raw traces, simulator binaries/builds, checkpoints and disk images remain outside this snapshot. The historical oversized-object blocker applies to the original repository, not this fresh repository. The clean submission is published at https://github.com/hatchling01/cache_predictor_isolation. Historical scientific limitations above remain unchanged. Archive copies already replace known host usernames; original evidence is untouched. Third-party image/kernel redistribution rights are not implied.
