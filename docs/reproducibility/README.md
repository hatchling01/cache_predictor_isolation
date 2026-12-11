# Reproduction and local artifacts

**Future commands only; no builds or runs executed at closure.** Current Stage 3A journal is exhausted; never reset it. A new authorized environment/namespace is needed to reproduce experiments.

Ubuntu 24.04 WSL2; Python 3.12.3; GCC/G++ 13.3.0; SCons 4.5.2; Boost 1.83; protobuf 3.21.12. Versions/locks: environment/ and requirements.lock.txt. Upstream gem5 v26 commit fed0e07e930fecf1e73dce94dd44e69a5bf70c46; Stage 1 6beab15986c8198fadbc4c7fb0eb1d6ba6b72242; Stage 2B 030b98be3d6f436035be178e8b9b3072aca64250. Final executable SHA-256 69237a19bdca8e1cec598bbee9823043d229746f410372b1d860a48c7cef9292. Full source modifications are retained as patches with manifests.

Native layout: ~/cache_predictor_isolation/{simulator,resources,checkpoints,benchmarks,.venv}. Keep builds off /mnt/c. Serial FS restores require approximately 16–17 GiB RSS despite guest mem=512M. Third-party MiBench notices remain; SPEC licensing was not established. Disk/kernel redistribution terms must be checked independently.

```bash
# Expensive future reproduction — DO NOT run on accepted result directories
bash scripts/build/build_gem5.sh
bash scripts/build/build_benchmarks.sh
bash scripts/run/run_stage0.sh
python3 scripts/build/apply_stage1_patch.py
bash scripts/build/build_stage1.sh
bash scripts/run/run_stage1.sh equivalence
bash scripts/run/run_stage1.sh applications
# Full-system command details/options and resource hashes are in manifests:
bash scripts/run/run_stage2a.sh --help
bash scripts/run/run_stage2b.sh --help
bash scripts/run/run_stage2c.sh NEW_REVIEWED_PLAN.json
```

Stage 0 expects checksum 1750240 and 1,700-counter equality. Stage 1 native application checks, partition/replay validation and final-patch reconstruction commands are in [the original guide](../STAGE1_README.md). Stage 2A expects twelve turns/24 markers, 4,600 user instructions/5,273 body cycles in the historical short workload; see [FS setup](../full_system_setup.md). Stage 2B uses [production tests](../../tests/stage2b/test_isolation.py) and [patch manifest](../../patches/stage2b/isolation/source.json).

Stage 2C plans pin seed 11 primary, seed 12 polarity, totals/warm-up and per-point checkpoints. Existing workload_build.json records binary SHA/geometry. Never rebuild a binary before restoring a checkpoint that embeds its old version. Missing checkpoint preparation is expensive execution, not offline analysis. Full raw data/checkpoints are local; compact CSVs suffice to reproduce submission plots, not to independently revalidate every omitted raw event.

The [Stage 3A runner](../../scripts/run/stage3a_pilot.py) and sibling lightweight tests are preserved copies. Historical consolidation expects the helper one directory above the repository; preserve that layout on a future authorized reproduction. The first successful command used `run C_i32_P0M_s11 --reviewed --authorize-one-run --replace-attempt-1`; later cases used one label and the first two flags. **No next execution is authorized and no budget reset is supported.** KVM must be accessible non-root O_RDWR with API 12. Approved group membership needs a refreshed group context; never chmod 777, run gem5 as root or substitute Atomic for a failed KVM restore.

```bash
# Offline figure/table reproduction only
 timeout --signal=KILL 30s python3 scripts/analysis/closure/build.py data
 timeout --signal=KILL 30s python3 scripts/analysis/closure/build.py docs
 timeout --signal=KILL 30s "$HOME/cache_predictor_isolation/.venv/bin/python" scripts/analysis/closure/build.py figures
```

Sources: [compact extracts](../data/README.md), [figure captions](../figures/README.md), historical reports/manifests, patch hashes and recorded package versions. Images, checkpoints, executables/builds and large traces remain local due size and third-party licensing review. This is documented reproducibility, not a new clean-room rebuild.

## Reading provenance before attempting reproduction

The published repository is a clean submission snapshot. Its initial commit is not the original development commit graph, and its source patches identify simulator versions outside that graph. The immutable archive inventory records the extraction baseline; the clean-release inventory records the snapshot's current file hashes after permitted documentation changes and exclusions. Neither inventory asserts that omitted multi-gigabyte raw traces, executables or disk images are present. A reviewer can reproduce the published figures from compact data without being able to independently rerun every historical raw-event check.

Expensive reproduction therefore starts with source and resource provenance, not with launching a convenient runner. Match the upstream and instrumented simulator commits, patch fingerprints, guest binary, inputs and checkpoint manifest. A changed binary embedded in an existing checkpoint is not repaired by changing a host path. A changed kernel or frontend configuration may invalidate the ownership contract even if the program boots. The clean snapshot withholds one third-party portable Patricia file because its separate license notice was absent from the evidence archive; its recorded historical measurements and provenance remain available, but redistribution/reconstruction requires the appropriate upstream notices.

## Validation sequence and expected stopping behavior

Native arithmetic/output checks precede scientific interpretation. Configuration checks confirm processor and cache parameters. Instrumentation equivalence compares the unchanged architectural populations; event accounting and independent replay then validate the observation stream. Full-system execution additionally requires scheduler corroboration, registration order, stable no-reuse address spaces, original-owner lifecycle balance and explicit unknowns. Cache snapshot totals reconcile with compatible native access/miss totals. A failed criterion should preserve its directory and stop further expansion rather than trigger automatic reruns.

The Stage 3A journal is operational state, not a disposable cache. Failed initialization consumed an attempt and the replacement required explicit authorization, a distinct path and a documented ceiling increase. The accepted five-attempt journal is exhausted. Copying source into a fresh directory does not authorize resetting that scientific budget. New experimental execution requires separate approval and an explicitly defined new namespace; this documentation task performs none.

## Portable paths and resource interpretation

Examples use the user's native Linux project root and a repository working directory, rather than exposing the historical private filesystem. Relative links connect submitted artifacts; original sanitized manifests can still describe the shape of a local path. Those examples are not proof that resources are installed on another machine. Full restores need substantially more memory than the guest-visible 512 MiB because the configured backing range is larger. Sequential execution was therefore an experimental resource control, not merely an optimization convenience.

KVM availability requires actual non-root read/write opening and API verification, not just a virtualization flag in cpuinfo. A group-membership update must be reflected in the invoking process. No device permission weakening, root gem5 invocation or Atomic substitution is part of the accepted path. Host timing and RSS are recorded independently of simulated cycles, and deterministic replay comparisons exclude those host-dependent quantities.
