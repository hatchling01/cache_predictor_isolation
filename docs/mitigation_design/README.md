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

## Observable signals and decision semantics

A realizable controller cannot wait for a complete offline trace to learn whether a fetch eventually served useful instructions. It could instead maintain bounded online counters for committed-code refetch, observed recovery and fetch starvation, while allowing unresolved or merged origins to remain uncertain. Such signals are proxies with their own sampling bias. A high refetch count does not by itself prove that a different victim would help, and a low recovery count does not imply instruction-cache reuse. The proposal therefore requires multiple signals and a minimum sample threshold rather than a single miss-rate threshold.

Original-owner retention remains important even in the proposed controller. A fill can complete after a domain transition, so attributing it to the currently active process would contaminate per-domain feedback. A resolved branch can also leave outstanding memory activity behind. The existing lifecycle work identifies the bookkeeping requirement, but it does not supply a validated adaptive algorithm or guarantee that every cache effect can be attributed exclusively to one protected owner.

## Architectural placement and transition costs

A slow epoch controller would sit beside the L1I replacement interface, leaving predictor banking and its guarantees unchanged. If it switches between recency and RRPV ranking, metadata must have defined semantics at the transition. Keeping both rankings updated consumes storage and energy; initializing a new ranking deliberately creates a transient cold policy. Neither approach is free. Candidate selection logic, counter widths, update ports, sampling windows, hysteresis and minimum dwell time must all be specified before implementation costs can be estimated credibly.

The illustrative bit counts above are consequently a starting point for a design study. They exclude pending-request tags and protection mechanisms, and cannot be used as measured area. A threshold chosen after observing C/D could overfit those two inputs. Evaluation would need separately selected inputs and fixed tuning rules, with both static policies as controls. A dynamic policy also requires evidence that transition overhead does not erase the retention benefit.

## Security constraints and evaluation boundary

The controller must never exchange predictor isolation for performance. Even with a fixed predictor mode, shared replacement decisions or shared controller history could expose information across domains. Per-owner counters reduce one coupling but do not isolate the cache's contents or timing. Unknown and kernel traffic need explicit policies rather than being charged to the last protected user. A conservative fallback must preserve the functional contract when samples are sparse or ownership is ambiguous.

These constraints define future evaluation, not completed engineering. The present results motivate testing whether reuse-sensitive adaptation is useful; they do not demonstrate an adaptive speedup, channel mitigation or stable policy selector. No new source mechanism, simulation or hardware validation was performed for this documentation.
