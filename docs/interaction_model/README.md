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
