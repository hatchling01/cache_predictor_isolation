# Proposed adaptive, isolation-aware L1I replacement

**PROPOSED ONLY — not implemented, compiled, simulated or validated.** The evidence compares static LRU/SRRIP, not adaptation. C motivates reuse-sensitive retention; D warns that miss pressure alone is insufficient. No expected speedup or security benefit is assigned.

![Conceptual controller](../figures/14_proposed.svg)

Figure 14: conceptual L1I controller using current/past signals within a fixed predictor isolation mode, not a validated microarchitecture.

Candidate hardware signals: instruction misses/accesses, committed-code reuse buckets, evicted-line refetch, fetch starvation, branch recoveries and owner transitions. Eventual offline wrong-path labels are unavailable online; unresolved/mixed requests must remain explicitly uncertain. Place a slow epoch controller beside the L1I tag/replacement interface, with original-owner attribution and protected controller counters.

Illustrative metadata: 512 lines × two RRPV bits = 1,024 bits, plus recency state if both rankings are retained. Eight 16-bit epoch counters per two protected domains add 256 bits; two 2-bit policy states add four bits. This is an example encoding, not a complete hardware cost: comparators, tags, pending requests, K/U rules, update energy and mux delay remain unmeasured. Metadata conversion requires parallel state or deliberate cold initialization; never reinterpret timestamps as RRPVs.

```text
at each bounded epoch, with predictor isolation unchanged:
    accumulate past/current original-owner counters
    if insufficient samples or unknown ownership: retain conservative setting
    elif recurrent evicted-code reuse and fetch stalls: favor retention
    elif sustained streaming and little reuse: limit retention
    apply hysteresis and minimum dwell time
    never relax predictor isolation guarantees
```

Shared adaptation itself may leak or couple domains. Consider per-domain state, bounded updates and fixed control epochs; counter partitioning does not secure the shared cache. Future authorized evaluation would compare both static policies, model transition/area/latency costs, vary independent inputs and intervals, measure reuse and frontend bottlenecks, validate FS provenance and examine adversarial channels. None is completed here.
