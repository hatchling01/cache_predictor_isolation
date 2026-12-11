# Microarchitectural event lifecycle (gem5 v26)

Reference SHA: `fed0e07e930fecf1e73dce94dd44e69a5bf70c46`. The Stage 0 source remains at `~/cache_predictor_isolation/simulator/gem5`; the observational worktree is `gem5-stage1` beside it. Source excerpts are retained in `logs/stage1/source_sections.txt`. Complete changes and exact commits are in `patches/stage1/`.

```mermaid
flowchart LR
  P[Fetch / BAC: predict dynamic branch] --> H[BPredUnit history / predicted next PC]
  H --> V[Fetch virtual request + ancestry snapshot]
  V --> T[Timing address translation]
  T --> I[L1I lookup + hit metadata touch]
  I -->|miss| M[MSHR allocation or target merge]
  M --> L[L2 request / memory]
  L --> F[Cache response / fill]
  F --> R[Victim selection: invalid way or valid eviction]
  R --> U[Insertion / replacement metadata reset]
  I --> C[Fetch response accepted or discarded]
  U --> C
  H --> E[IEW execution: actual direction / target]
  E --> S[Commit feedback / BAC recovery / squash]
  E --> K[In-order retirement]
  S -. does not cancel issued cache transactions .-> F
```

The diagram is an event pathway, not a serial timing dependency. Branch execution and cache activity overlap. A fill may precede or follow recovery. In the classic model, tag and replacement decisions update simulator state at function execution time even when a response/data-ready latency is scheduled later. These timestamps describe the simulator's decisions, not a claim about silicon pipeline implementation.

| Stage | Actual release interfaces and identifiers | Lifetime / interpretation |
|---|---|---|
| Prediction | `src/cpu/o3/fetch.cc: Fetch::fetch` calls `src/cpu/o3/bac.cc: BAC::updatePC`; coupled mode calls `src/cpu/pred/bpred_unit.cc: BPredUnit::predict` | Dynamic `InstSeqNum`, hardware `ThreadID`, PC, effective predicted direction/target, raw conditional direction and BTB hit. `PredictorHistory` holds conditional history, RAS and indirect history until commit or squash. |
| Prediction state | `src/cpu/pred/bpred_unit.hh: PredictorHistory`; `tournament.hh: BPHistory`; `TournamentBP::lookup/updateHistories/update/squash` | Multiple branch histories coexist. Local/global speculative histories are distinct from committed counter updates. Sequence identity is not an execution-domain ID. |
| Fetch creation | `Fetch::fetchCacheLine` creates shared `Request` with `INST_FETCH`, PC, requestor ID, context ID and task ID | The observer snapshots relevant unresolved ancestry at virtual-request creation, before timing translation. This is not proof of an accepted cache transaction. |
| Cache issue / retry | `Fetch::finishTranslation`, `icachePort.sendTimingReq`, retry callbacks | Translation can finish after squash and be suppressed. A port request can be retried. Actual first L1 tag/access records identify cache entry; creation alone does not imply a miss/fill. |
| Request identity | `src/mem/request.hh: Request`, `src/base/extensible.hh: Extensible/ExtensionBase` | A shared Request can belong to successive Packets. Request copies clone extensions. Observer IDs are monotonic; clones receive a new ID plus parent ID. No retained raw pointer is used as a permanent identity. |
| Tag access | `BaseCache::access`, `BaseSetAssoc::accessBlock` in `src/mem/cache/base.cc` and `tags/base_set_assoc.hh` | A valid tag hit touches replacement metadata, even when higher-level command/permission semantics yield a different outcome. Native `incHitCount/incMissCount` are instrumented separately for exact compatible accounting. |
| MSHR | `BaseCache::handleTimingReqMiss`, `allocateMissBuffer`, `MSHR::allocateTarget`, `QueueEntry::Target` | Merging adds a consumer, not another fill. Offline identity uses cache + physical block + allocation event. Incoming responses may carry the first target's Request; all recorded merged participants must be considered. Deferred/maintenance transactions outside the validated L1I read-only case need additional care. |
| Lower transaction | `BaseCache::sendMSHRQueuePacket`, `createMissPacket`, memory-side timing port | Accepted transactions are recorded after send returns true. Downstream synchronous handling may already have emitted same-tick events. Retries are not counted as accepted transactions. |
| Fill / replacement | `BaseCache::recvTimingResp/handleFill/allocateBlock/handleEvictions/invalidateBlock`; `BaseSetAssoc::findVictim/insertBlock` | A fill call, successful allocation, victim candidate, valid-line replacement and invalidation are distinct events. A failed candidate is not counted as a successful eviction. Set/way are supplied by the actual `CacheBlk`/`ReplaceableEntry`. |
| Metadata | `replacement_policy::LRU::LRUReplData::lastTouchTick`; tags call `touch/reset`, invalidation calls `invalidate` | An observational public accessor reads existing timestamp state. No replacement-policy choice or timestamp is modified by the observer. Only the selected LRU baseline's metadata is interpreted. |
| Actual execution | `src/cpu/o3/iew.cc: IEW::executeInsts` after execution, before `updateExeInstStats` and misprediction handling | Resolved records refer to executed control micro-ops with no fault. Actual next PC is calculated on a clone, leaving instruction state unchanged. This is execution-stage observation, not necessarily earliest decode-stage knowledge. |
| Recovery | `IEW::squashDueToBranch`, commit/BAC feedback, `BPredUnit::squash` overloads, `Fetch::squashFromDecode/Commit` | BPU correction can precede actual execution for early direct-branch target redirects. A generic squash can instead arise from faults, syscalls or memory ordering. Branch-history discard is not automatically a wrong-path verdict. |
| Retirement / consumers | `src/cpu/o3/commit.cc: Commit::commitHead` at `rob->retireHead`; `Fetch::buildInst` | Dynamic sequence IDs associate decoded micro-ops with previously received fetch buffers. Both end lines of a known-length X86 instruction are considered; unknown lengths are marked ambiguous. Request bytes may serve both retired and discarded consumers. |

Fetch responses already sent through caches can return after recovery: `Fetch::processCacheCompletion` discards stale packets, but does not roll back tag contents or metadata. The observer retains ancestry and final consumer records across this lifetime. Requests that never reach L1I are excluded from L1I access denominators. Outstanding EOF requests and branches remain explicitly incomplete.

The selected coupled front end does not use an independently predicted FTQ fetch-target ID for each request. Fetch targets exist in the v26 decoupled path (`bac.cc`, `ftq.hh`), but that path is not validated here. Instrumentation supports the documented single-core, single-thread X86 baseline; general multicore attribution would require CPU identity in every branch key.
