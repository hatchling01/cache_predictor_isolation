# Stage 2A full-system setup and reproduction

Reuse Ubuntu-24.04 WSL, GCC, Python and the existing Stage 1 gem5 executable, commit `6beab15986c8198fadbc4c7fb0eb1d6ba6b72242`. No simulator build or installation is required. Read the official [X86 full-system tutorial](https://www.gem5.org/documentation/gem5-stdlib/x86-full-system-tutorial), [resource portal](https://resources.gem5.org/) and [KVM guidance](https://www.gem5.org/documentation/general_docs/using_kvm/). The tutorial's Ruby example is not copied: this project uses a release-native classic-cache hierarchy with all requested parameters explicitly checked.

Resources come from the official legacy catalog and public gem5 distribution. Catalog bytes, URL and checksum are saved in `results/raw/stage2a/setup`. Kernel: [Linux 5.4.49](https://dist.gem5.org/dist/v22-1/kernels/x86/static/vmlinux-5.4.49), 26,557,912 bytes, SHA256 `da3d5e7dbf696b977f635d1123e06b324af873183d90111101ced005dc64e174`. Disk: [Ubuntu 18.04 gzip](https://dist.gem5.org/dist/v22-1/images/x86/ubuntu-18-04/x86-ubuntu.img.gz), 688,119,691 bytes, unpacked 2 GiB, SHA256 of unpacked image `00aed79a5b91fbd97885944c3f70511e19756d4f6ae9e13e15322ab9c8759905`. Both match official MD5 metadata and actual boot compatibility is validated, rather than inferred from catalog age. The resource script reuses existing files and checks them. Base disk is read-only with a gem5 COW overlay; no image construction or mounting is necessary.

From the project directory in WSL:

```bash
python3 scripts/setup/stage2a_resources.py
python3 scripts/setup/stage2a_resources.py --fetch
bash scripts/run/run_stage2a.sh setup
```

Setup records previous-stage hashes once, compiles the static guest, saves symbols/native output and creates a base64-delivery guest script in native WSL storage. It does not overwrite prior stage artifacts. Kernel/disk and checkpoint paths are under `/home/USER/cache_predictor_isolation/`. Repeating setup regenerates only Stage 2A-owned guest files; preserve its recorded hashes when reproducing an accepted run.

The current user's ordinary groups cannot open `/dev/kvm`. The following Windows PowerShell entry point launches a short root helper, adds the KVM device group only to its own supplemental groups, drops to UID/GID 1000 and then executes the normal runner. It changes no account membership, device permissions or host configuration. Use an already KVM-authorized user directly where available. Actual successful commands were:

```powershell
wsl -d Ubuntu-24.04 -u root -- python3 /mnt/c/Users/USER/Downloads/computer_systems_project/cache_predictor_isolation/scripts/run/stage2a_kvm.py run --label boot_kvm_apic --boot-cpu kvm
wsl -d Ubuntu-24.04 -u root -- python3 /mnt/c/Users/USER/Downloads/computer_systems_project/cache_predictor_isolation/scripts/run/stage2a_kvm.py run --label restore_off_v2 --restore --boot-cpu kvm --mode off
wsl -d Ubuntu-24.04 -u root -- python3 /mnt/c/Users/USER/Downloads/computer_systems_project/cache_predictor_isolation/scripts/run/stage2a_kvm.py run --label restore_targeted --restore --boot-cpu kvm --mode aggregate --trace
```

Existing output directories are never overwritten. On this completed workspace, use the existing checkpoint and new labels for repetitions; do not repeat the boot command against the existing checkpoint. Each run has the exact command, source/executable/resource/configuration/workload hashes, source snapshot, seed, stdout, native stats and `/usr/bin/time -v` output. Earlier accepted configurations are preserved beside their runs; the final configuration includes the restore-startup fix and bounded trace controls.

The validated path is KVM (`usePerf=False`) → drained post-boot checkpoint → classic cache invalidation for the live continuation → O3 with timing memory mode. One event queue and zero simulation quantum avoid delaying ROI exits. `nosmp` must not be supplied: it prevented I/O APIC setup and stalled IDE probing. One configured core and `maxcpus=1` still enforce one guest core. Atomic→O3 is supported by the release switcher; actual Atomic boot cost was measured but complete Atomic boot was not validated. Do not report it as a successful boot.

The original one-rank DDR4_2400_16x4 geometry and 16 GiB physical backing remain; Linux is capped at 512 MiB to limit initialization. Native restore peaks near 16 GiB RSS because the checkpoint serializes the full backing. Run restores serially on this 30 GiB host. The checkpoint inventory gives exact size and per-file hashes. Its COW disk, memory, architectural register and device state must remain together with the base disk. `m5.checkpoint` drains and writes back memory; classic cache serialization records a bad-dirty-cache guard, not line data/LRU state. Tournament tables and speculative histories are not saved as a transferable warm predictor. A fresh O3 model starts with its own pipeline/predictor state. Identical prefix execution produces the validated repeatable measurement warm-up; future experiments must define their own controlled warm-up.

On restore, call `m5.simulate(0)` after instantiation and before CPU take-over so pending startup callbacks run once. No positive guest execution interval is requested there. Generated events verify the same switch tick, marker ticks and architecture as the live continuation. Cache contents remain shared across the actual process transitions; only experiment setup starts cold. No checkpoint/drain/invalidation is performed at the A/B handoffs.

Analysis, without further simulation:

```bash
python3 scripts/analysis/stage2a.py
python3 scripts/analysis/stage2a_trace.py
python3 scripts/analysis/stage2a_report.py
```

The trace processor verifies the original stream hash and a lossless gzip roundtrip before removing the uncompressed copy; it is safe to reread the archive. The report audit checks source trees, old artifacts, trace archives, per-run snapshots and output hashes. Raw ftrace, host markers, statistics and the small processed JSON files are the evidence. No publication figures or parameter sweep is generated.
