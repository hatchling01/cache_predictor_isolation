# Exact measured factorial identity

**Measured contrast decomposition, not predictive regression or causal identification.** For one fixed scope, define T0=T(LRU,P0M), Delta_r=T(r,P0M)−T0, Delta_p=T(LRU,p)−T0. Then:

```text
I(r,p) = T(r,p) - T(r,P0M) - T(LRU,p) + T0
T(r,p) = T0 + Delta_r + Delta_p + I(r,p)
normalized interaction = I(r,p) / T0
```

| Condition | Scope | T0 cycles | Delta_r | Delta_p | I cycles | I/T0 |
| --- | --- | --- | --- | --- | --- | --- |
| C | roi | +870,168 | -7,055 | +146,522 | +1,795 | +0.206282% |
| C | total_main | +2,020,901 | -41,376 | +156,145 | -5,753 | -0.284675% |
| C | end_to_end | +8,192,240 | -36,177 | +154,931 | -5,701 | -0.069590% |
| D | roi | +2,748,745 | +7 | -34 | +62 | +0.002256% |
| D | total_main | +3,223,380 | +3,159 | -505 | -18 | -0.000558% |
| D | end_to_end | +9,222,254 | +26,803 | +69 | -194 | -0.002104% |

Six independently recomputed identities exactly reconstruct the SRRIP/P2 cell. Relative isolation overhead uses each policy's own P0M denominator, unlike I/T0. Both absolute times can improve while relative overhead rises.

C ROI gains −7,055/−5,260 cycles yield I=+1,795. Main gains −41,376/−47,129 yield I=−5,753. Outside-ROI main interaction is −7,548; end-to-end outside ROI is −7,496. D outside-ROI values are −80 and −256. These are arithmetic scope differences, not causal assignments to kernel/cache events. Equal application work need not equal asynchronous kernel instruction counts.

Miss interaction C: (935−848)−(2145−1848)=−210. D: (197845−197838)−(197823−197819)=+3. CPI=native O3 cycles/retired instructions; MPKI=1000×misses/instructions in the same scope. Main/end-to-end costs use elapsed cycles and separately retain native IPC. Miss counts do not specify overlap, memory parallelism, frontend bottlenecks or recovery cost. Never divide cycle differences by miss differences and call the quotient a causal miss penalty. No four-point regression or fabricated error bars are fitted.

[Full precision](../data/interaction.csv), [source measurements](../data/stage3a.csv), [generator](../../scripts/analysis/closure/build.py), [architectural interpretation](../architectural_analysis/README.md).

## Reference coding and what the identity means

The decomposition uses LRU/P0M as its reference cell for a deliberate architectural reason. P0M shares protected-user conditional tables while separating kernel and unknown state in the same way as P2. Changing to P2 then changes protected organization/geometry under the same non-user routing structure. Replacing that reference with P0 would combine this contrast with the effect of separating K/U. Likewise, replacement means L1I policy only; the design does not estimate an independent L2-policy effect.

The identity is exact because its terms are defined from observed cells, not because independent mechanisms have been proved additive. Delta_r is the measured policy change when user prediction is shared. Delta_p is the measured predictor change under LRU. I is the remaining difference required to reconstruct the fourth observed cell. That remainder can include timing feedback among fetch, cache transactions, branch recovery and execution outside the marked arithmetic. Calling it interaction is descriptive; it does not identify a unique physical pathway.

## Ratio changes versus differences

Absolute isolation contrast and relative isolation overhead have different denominators. Under LRU, C's ROI difference is 146,522 cycles relative to 870,168. Under SRRIP it is 148,317 relative to 863,113. Both the numerator and denominator move in the direction of a higher overhead ratio, even though each SRRIP cell is faster than its LRU counterpart. A smaller cache miss contrast cannot algebraically guarantee a smaller cycle difference or ratio, because the miss metric and cycle metric are different observed quantities.

Normalizing I by T0 avoids changing the reference denominator midway through a reported interaction. However, it does not make ROI, main and end-to-end normalized values directly identical questions: each scope has a different baseline and contains different work. The full-precision table retains those definitions, preventing a large percentage from being created simply by choosing a smaller convenient denominator.

## Boundary decomposition and uncertainty

ROI is a sum of disjoint intervals, whereas main is a contiguous interval. Their subtraction includes user glue, synchronization and scheduling between bodies. End-to-end adds an earlier prefix and final handshake. C's negative outside-ROI contribution is an exact arithmetic consequence of the saved scope measurements, but it cannot distinguish an interrupt change from altered overlap or another frontend effect without more evidence. Equal arithmetic output and equal retired-user work do not eliminate asynchronous kernel activity.

No confidence interval follows from deterministic replay. The four SRRIP experiments are four controlled cells, not four independent observations of one statistical model. The identity makes no prediction for an unseen workload, interval or policy and does not justify fitting a general regression. Its scientific value is a reproducible comparison whose controls, scope and limitations are explicit.
