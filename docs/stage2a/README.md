# Stage 2A — full-system Linux execution

## Key Findings, Insights and Implications

* This is full-system feasibility and repeatability evidence, not representative isolation performance.
* Real scheduler corroboration replaces artificial simulator-context assumptions; CR3 alone does not name a task.
* Accepted restores match 43,184 non-host counters while reconstructing cold cache/predictor state, not saving warm history.
* Startup ordering and non-root KVM access are reproducibility requirements, not experimental treatments.


**Feasibility validated.** SE lacks simulated kernel scheduling/address-space transitions. Changing gem5 ThreadID or swapping an SE program cannot establish OS domain isolation. Existing Stage 1 gem5 boots Linux 5.4.49 / Ubuntu 18.04; KVM accelerates preparation and checkpoints, then O3 measures the controlled workload. Atomic preparation was measured but too expensive; it was not substituted for the accepted KVM path. `m5.simulate(0)` after restore handles startup before takeover.

The board keeps 16 GiB backing while Linux sees `mem=512M`. Two forked processes pinned to CPU 0 alternate through blocking pipes. Independent ftrace corroborates all twelve turns and 24 work markers: 51 switches overall, 11 direct A/B switches. Final A/B values 588 / 15295377651975089524 match independent arithmetic. Marked bodies total 4,600 user instructions / 5,273 cycles.

| Accepted historical run | Host seconds | Peak RSS KiB |
|---|---:|---:|
| KVM boot + O3 | 93.849 | 381,184 |
| Restore off | 90.671 | 17,032,960 |
| Targeted restore | 245.069 | 17,033,728 |

Both restores match 43,184 non-host counters with zero differences. Checkpoint creation took 28.121 s and 62,036,139 bytes; restored instantiation took 34.433 s. Downloads/unpack/checksums historically cost 142.591 s. No such work was repeated for closure.

A bounded trace observes CR3 at `load_new_mm_cr3`; ExecAsid remains zero. CR3 writes are not process switches: threads share address spaces, kernel tasks borrow mm, and KPTI can introduce alternate roots. The accepted guest uses nopti/nokaslr. Guest ftrace clocks are not equated with gem5 ticks.

**Cold restore semantics:** classic cache serialization stores `bad_checkpoint`, not resident data/LRU timestamps. Accepted checkpoints mark it false and construct replacement metadata afresh. Repeatability is pinned architectural state plus cold-start/warm-up prefix, not preserved predictor/cache contents. Original setup failures (APIC/IDE, startup ordering, Atomic cost) remain documented rather than relabeled as samples.

[Report](../../reports/STAGE2A_REPORT.md), [status](../../reports/STAGE2A_STATUS.json), [FS setup](../full_system_setup.md), [domain semantics](../execution_domain_semantics.md), [configuration](../../configs/experiments/stage2a/full_system.py), [source](../../benchmarks/source/stage2a/alternating.c), [validation](../../results/processed/stage2a/validation.json).

## Detailed feasibility investigation

### 1. Motivation and objectives

The project needed to move from identifying speculative cache effects to studying predictor state across execution domains. Syscall emulation executes application binaries but does not simulate the guest kernel's scheduler, system calls and address-space transitions. Consequently, changing a simulator context would not test ownership through real kernel entry and process switching. Stage 2A asked whether the existing instrumented simulator could execute a bounded, independently checked Linux workload under O3 without first undertaking a kernel or simulator redesign.

### 2. Architectural fundamentals

A hardware thread, an operating-system task and an address space are distinct entities. Several software tasks can run sequentially on one hardware thread; threads may share an address space; a kernel thread may borrow a user mm. On X86, CR3 identifies a translation root but does not directly provide a verified process name. Privilege distinguishes user from kernel execution but cannot distinguish A from B. This stage established observable scheduling and address-space evidence while deliberately postponing prediction-time ownership implementation.

### 3. Inherited problems

Stage 1 supplied instrumentation and a validated O3 baseline, but no actual Linux switching experiment. Its request ancestry also showed why delayed operations could survive a recovery boundary. Any later isolation policy would need to preserve original ownership through such boundaries, not merely read the task active at update time. Before that implementation, the project needed a reproducible guest, useful work markers and independent scheduler evidence. Boot success alone would not satisfy these requirements.

### 4. Preparation alternatives

Atomic execution was an available path for boot and setup, but its measured host cost was unfavorable. One reduced-memory Atomic trial was stopped after 165.276 seconds; the retained snapshot showed substantial initialization work rather than a finished research measurement. KVM offered hardware-assisted preparation using the existing host virtualization support. The accepted design uses KVM to reach an architectural checkpoint and O3 for detailed measurement. It does not compare Atomic measurements against KVM-based cases as interchangeable performance samples.

### 5. Selected approach and environment rationale

Existing Linux 5.4.49 and Ubuntu 18.04 resources were used rather than compiling a new guest kernel. The single-core configuration retains the established caches, predictor and DRAM geometry. Linux sees 512 MiB through its boot command line, limiting initialization while keeping the 16 GiB simulator backing configuration unchanged. The guest disables KPTI and KASLR to bound address-space/privilege interpretation. Those settings are explicit experimental restrictions, not evidence that arbitrary protected Linux configurations are supported.

### 6. Checkpoint and takeover methodology

The reusable checkpoint stores architectural guest state after boot. Detailed execution restores that state, processes startup callbacks using `m5.simulate(0)`, then switches to O3. This ordering matters: the first restore attempt failed when takeover occurred before the frontend's startup state was ready. The zero-tick startup call fixes event ordering without changing source semantics or adding positive KVM execution to the measured interval. Cache/predictor warm state is not claimed to survive checkpoint serialization.

Classic caches serialize a dirty-data validity flag rather than their resident contents and replacement timestamps. The accepted checkpoint is not marked bad. On restore, policy metadata is reconstructed and the controlled prefix warms the system. Thus repeated restores validate a repeatable cold-start/prefix path. They are not measurements of restoring a warm predictor or converting saved LRU state to another policy.

### 7. Guest workload architecture

Two fork-created processes, named A and B and pinned to CPU 0, exchange tokens through blocking pipes. A runs its body and releases B, which performs its body and releases A. Their PIDs, parent relation and affinity are recorded. Arithmetic work is deliberately small and deterministic so independent Python calculations can verify every cumulative output. The workload is a feasibility probe, not a representative application mix. Its synchronization and console/ftrace collection costs are significant and must not be hidden inside a claimed pure context-switch cost.

### 8. Scheduling and marker pseudocode

```text
parent creates pipes and forks child
both tasks pin to guest CPU 0 and record identity
for each assigned turn:
    wait for the other task's token
    write independent ftrace identity/turn marker
    emit workbegin; execute deterministic body; emit workend
    pass token to the other task
validate arithmetic outputs, marker order and scheduled PID evidence
```

The ftrace record independently identifies the task Linux scheduled at each guest marker. It is not fed backward into an online predictor classifier. Guest clock values are not assumed identical to gem5 tick values, particularly across KVM/O3 calibration. Simulated cycles and native retired-user counters supply the processor measurement boundary.

### 9. Experimental design

The accepted design includes a booted execution and two checkpoint restores. The workload contains twelve alternating turns, A0/B0 through A5/B5, and 24 begin/end markers. One restored case disables detailed observation; another includes bounded targeted transition evidence. Failed setup directories remain separate. This progression tests execution feasibility, deterministic restoration and a specific address-space handoff without expanding into an application matrix or modifying predictor behavior.

### 10. Correctness and reproducibility criteria

Acceptance requires correct arithmetic, distinct guest task identities, verified affinity, expected marker order, scheduler agreement and intended generated hardware configuration. Both restored executions match the booted run on 43,184 non-host counter comparisons with zero differences. Matching includes marker-bound instruction/cycle/cache behavior, not just the final checksum. Host rates are excluded. The result is conditional on the pinned kernel, image, checkpoint, seed, workload and CPU path; it is not a claim that any future kernel or WSL environment reproduces those numbers automatically.

### 11. Numerical findings

The twelve marked bodies total 4,600 retired user instructions and 5,273 O3 cycles in each accepted run. Final A=588 and B=15295377651975089524 match independent arithmetic. Ftrace records 51 scheduler switches overall and 11 direct transitions between A and B. These counts differ because kernel/background activity and marker scope are not the same as direct protected-task switching. Inter-marker gaps contain both kernel work and user synchronization and are not labeled pure switch latency.

Historical resource costs also shaped later design: 28.121 seconds to create the checkpoint, 34.433 seconds for restored instantiation, and approximately 17 million KiB restored RSS. The full backing memory, not the guest-visible memory alone, explains the restore footprint. A single aggregate O3 rate of about 200,979 instructions per host second supported planning, but any extrapolated workload duration was labeled an estimate rather than a measurement.

### 12. Address-space interpretation

The targeted transition trace observes a CR3 write at the kernel's `load_new_mm_cr3` location while ExecAsid remains zero. This establishes a concrete translation-root transition, not a complete PID-to-CR3 database. Generic hardware context fields are therefore rejected as shortcuts to process identity. Later work must associate verified software identities with address spaces online, classify kernel execution separately and preserve ambiguity. That requirement is more demanding than observing that a CR3 write occurred somewhere between two markers.

### 13. Meaningful setup failures

An initial Python `None` prefetcher parameter was invalid and replaced by the expected null SimObject setting. Early KVM boots with `nosmp` disabled the APIC setup needed for the guest's IDE path; retaining one configured CPU and `maxcpus=1` without that flag restored progress. Other interrupted attempts and their exit signals remain documented. KVM device access also required a launcher that added the device group and dropped privileges before gem5. None of these failed attempts became accepted performance samples, and no kernel rebuild was used to conceal the setup issue.

### 14. Limitations

Marker agreement establishes who ran at selected boundaries, not every speculative branch's owner. CR3 reuse, shared-mm tasks, KPTI and arbitrary kernels remain unsupported for later automatic classification. The small work bodies and heavy synchronization are unsuitable for general performance conclusions. KVM boot counters with disabled perf support are unavailable rather than meaningful zero instruction measurements. Serialized cache semantics also prevent claims about saved warm-state continuity.

### 15. Lessons for ownership implementation

Full-system execution was feasible without introducing an artificial switching mechanism. However, neither guest PID markers nor a sampled CR3 event alone solved prediction-time ownership. The next stage needed a validated online registration mechanism, an explicit unknown state and immutable original-owner records. The high restore RSS and setup cost also favored sequential experiments and checkpoint reuse over broad repeated boot investigations.

### 16. Reproduction and source links

[Full-system setup](../full_system_setup.md), [execution-domain semantics](../execution_domain_semantics.md), [historical report](../../reports/STAGE2A_REPORT.md), [configuration](../../configs/experiments/stage2a/full_system.py) and [guest source](../../benchmarks/source/stage2a/alternating.c) describe the accepted path. Resource/checkpoint inventories refer to artifacts retained outside the clean submission. Reproduction commands are future instructions only; no boot, restore, checkpoint creation or simulation occurred during this documentation task.
