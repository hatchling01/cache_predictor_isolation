# Stage 2B.1 execution-domain ownership

The observer implements guest-assisted online registration, restricted to the existing single-core, nopti/nokaslr, fork-created A/B workload. See reports/STAGE2B_STATUS.json for the actual validation outcome. No predictor isolation is implemented.

## Selection and cooperation

Bare CR3 plus privilege distinguishes address spaces but cannot name a process. Stage 2A's one sampled CR3 write is insufficient to identify both domains. The cheaper alternative to kernel introspection is the existing workload call m5_work_begin(100+domain, round). The X86 decoder marks the gem5 operation IsNonSpeculative. The workbegin hook registers the caller's current CR3 with A or B online. No future scheduler record determines online ownership.

PID is not read by the observer. Guest ftrace independently records the scheduled PID and domain before each marker; validation correlates these with workload PID output and registration order/ticks. This association requires honest cooperating processes and the pinned no-reuse experiment. It is not a general Linux process-identity facility.

The current_task symbol/store remains a fallback, unused here. That approach still needs verified task-structure offsets. The existing kernel lacks DWARF type data and BTF. Matching debug-package investigation is deferred because this cheaper registration method can be tested without downloads, kernel compilation or image replacement.

## Online rules

Domains: 0 unknown, 1 A, 2 B, 3 kernel. User predictions before registration stay unknown. Registration never retroactively relabels pending predictions. Conflicting domain/CR3 claims, or a second CR3 claiming the same protected ID, are rejected and counted. Other user tasks remain unknown. Exec, address reuse, shared-mm threads, KPTI, multiple cores and untrusted registration are unsupported.

At the coupled frontend BAC::updatePC prediction call, the observer records ThreadID plus dynamic sequence number, PC, architectural user-mode bit and raw CR3. User ownership requires a prior registration. Non-user mode selects K. In the pinned low-user/high-kernel layout, PC/privilege disagreement produces unknown; PC alone never selects K or a protected domain. This is an ambiguity filter, not a privilege oracle.

The immutable prediction owner lives in a side table through speculative history update, IEW resolution, predictor correction/recovery, commit training and squash. Later current-context fields are diagnostic and never replace the original owner. Commit/squash releases the record. Predictions still in flight at final simulation exit are explicitly censored. Scope is the configured coupled frontend and single hardware thread.

Syscall/sysret microcode changes privilege during execution; control-register writes and IRET retain existing serialization. The observer adds no serialization, drain, cache flush or simulated delay. Boundary discrepancies must remain explicit. Agreement at guest markers alone is insufficient to establish every speculative privilege boundary.

## Validation

scripts/analysis/validate_ownership.py streams all recorded lifecycle events, checks original-owner invariance, online registration order, both user domains, kernel events, unknown coverage, ROI ownership and outstanding-context changes. It reuses independent Stage 2A arithmetic/ftrace checks without rerunning Stage 2A, and compares marker counters against the existing matched reference.

tests/stage2b/test_ownership_observer.py compiles the production header against lightweight ThreadContext doubles. Its component checks precede gem5 compilation and do not substitute for full-system privilege validation. All-dynamic-branch logging has a host cost; no performance conclusion is drawn. No timing-security or complete processor-security claim is made.

## Validated outcome

The targeted registration_v1 restore passes for this scoped cooperative mechanism: 12 independently corroborated registrations, zero recorded owner mismatches, 96.016367% known prediction coverage, and 43,184 matched non-host counters with zero differences. The 174,916 unknown predictions include 8,090 PC/privilege ambiguities. Original A/B owners survive kernel-entry squashes (102 A and 206 B records); 509 recovery events retain their original context despite a changed current context. Five predictions at final exit remain censored. See the report and validation JSON for exact denominators and limitations. Future isolation must give unknown a separate policy; this validation does not silently turn unknown into a protected identity.

## Stage 2B.2 functional ownership

Registration/classification now operate without OWNERSHIP_PREFIX or OWNERSHIP_SUMMARY. These switches select detailed or aggregate observation only. BAC passes the prediction-time Owner to BPredUnit before conditional lookup. PredictorHistory stores a const Owner; banked Tournament History stores const owner, bank and generation. Unconditional branches receive the same capture before their global-history allocation/update path. Terminal observer erasure is not used to recover functional ownership.

P0 preserves shared legacy behavior. P0M/P1 route A/B to the user bank, K to its dedicated full bank and U to another full bank. P2/P3 provide separate A/B banks, retaining dedicated K/U banks. Unknown and ambiguous predictions cannot reach protected banks in those configurations. Already pending unknown records are never relabeled at registration. Actual per-configuration registration/ownership evidence is independently checked against each run's guest scheduler output.

Each operation validates the saved owner-to-bank mapping. P1 additionally checks generation on speculate, correction, training and squash; stale terminal records are released without restoring or training the reset bank. P2/P3 audit private-state retention on protected reentry, distinguishing unchanged state from legitimate late updates by the original owner. No new scheduling, drain or cache operation is introduced.
