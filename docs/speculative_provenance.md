# Speculative fetch provenance

The baseline has one X86 O3 hardware thread/context and a coupled front end. Dynamic branch keys are instruction sequence numbers within that CPU, with thread IDs present in trace records. Fetch records carry actual context/requestor information where available; a hardware thread or Request context is not treated as a security domain.

At virtual fetch-request creation, the observer snapshots predictions that have not resolved, plus resolved bad predictions awaiting recovery. Correctly resolved branches leave this set; recovery removes the corrected path from future snapshots. History commit/discard is tracked separately. An empty snapshot means no *observed relevant unresolved ancestry at creation*, not that all bytes are non-speculative or useful.

Request extensions assign stable IDs. A copied Request receives a distinct child ID and parent lineage; Packets sharing a Request retain its ID. Offline reconciliation resolves cloned identities back to observed fetch origins. MSHR allocation and merge events reconstruct a cache-block transaction's participants without manufacturing one fill per target.

Accepted fetch responses update the virtual fetch-buffer identity. Decoded micro-ops associate with the first and last 64-byte lines of their X86 instruction length; zero lengths or missing buffer identities are ambiguous. Buffer identity remains available across a recovery when gem5 retains that data. Retired/discarded/pending consumer associations are finalized after the run. Association counts are not architectural instruction counts, especially for microcoded or boundary-spanning instructions.

Mutually exclusive categories, with precedence:

1. **Mixed**: known retired and discarded consumers; a bad-path-associated origin that also serves retired consumers; or an effect with multiple merged fetch origins (including unknown contributors).
2. **Unknown**: incomplete byte association, pending consumers, missing origin, unresolved/discarded ancestry without a proven bad ancestor, or an invalidation with no originating request.
3. **Wrong-associated**: at least one recorded ancestor is corrected/mispredicted, with no recorded retired consumer and no unresolved byte-mapping ambiguity. This proves an association to a bad predicted path, not that the entire line is useless or polluted.
4. **No ancestry**: no relevant observed unresolved branch at creation and no contradictory discarded-consumer evidence. It does not certify that the line lacks bytes from a branch discovered later in that same fetch buffer.
5. **Confirmed**: all recorded ancestors resolve and commit without a recorded bad prediction, and no contradictory consumer discard remains.

The implementation follows this conservative precedence; pending/ambiguous status can keep an otherwise bad-associated request unknown. Source `model.py` and tests are authoritative for exact rules. Each relevant event belongs to one category, including unknown. Results report event counts, denominators, category fractions and precise-associated coverage (no ancestry + confirmed + wrong-associated); mixed/unknown are reported separately.

Temporal classification uses the actual execution-resolution event of the oldest observed bad ancestor: before or after its event ID, which resolves same-tick ordering. When execution resolution is absent, timing is explicitly `unobserved_resolution`; a recovery timestamp is not silently substituted. Multiple bad ancestors and mixed MSHRs are retained as ambiguous associations rather than exclusive wrong-path effects.

Limitations include unknown/injected instruction lengths, internal ROM micro-ops, later-discovered branches within a fetch block, partial/mixed useful bytes, unretired EOF state and secondary-cache protocol transformations. The mechanism does not tag every byte's branch ancestry, does not support validated multicore identities, and does not infer an OS domain. All coverage claims are bounded to measured events and the validated configuration.
