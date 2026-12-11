# Stage 0 interim report

Status: **PARTIAL PASS**, stopped at Task 0.3 authentication blocker on December 8, 2026 (America/New_York).

## Completed work

Audited Windows and the existing Ubuntu-24.04 WSL2 distribution. Created all requested directories under `cache_predictor_isolation/`, initialized local Git, and added generated-file exclusions. No remote was created. Checked the official gem5 build documentation at https://www.gem5.org/documentation/general_docs/building. It documents Ubuntu 24.04, GCC 11–16, Python 3.10+, SCons 4+, and an X86 optimized build target. A release and SHA have not yet been selected; the documentation currently describes v26.0 requirements and must be matched against the eventual pinned release.

## Measured environment

Windows 11 Enterprise 10.0.26300, AMD Ryzen 9 9950X, 16 physical cores and 32 logical processors. Host visible RAM: 64,647,640 KiB. Free disk at initial audit: 518,944,342,016 bytes. Ubuntu reports 24.04.5 LTS, x86_64, WSL2 kernel 6.6.87.2. Linux has approximately 30 GiB RAM (29 GiB available), 8 GiB swap and 951 GiB free native-filesystem space. HTTPS GitHub connectivity succeeded from both Windows and Linux. See machine-readable audit and raw Linux audit log for snapshots.

Existing GCC 13.3.0, GNU Make 4.3, Git 2.43.0, Python 3.12.3 and pip 24.0 were verified. No functioning tools were reinstalled. Missing packages and exact queried versions appear in `environment/installed_versions.txt` and `logs/linux_audit.log`.

## Errors and blocker

Initial sandbox CIM and WSL queries returned access denied. Authorized read-only queries outside the sandbox succeeded, establishing that these were sandbox access restrictions rather than evidence of absent WSL.

`sudo -n true` reported `sudo: a password is required`. Ubuntu development dependencies are incomplete: SCons, m4, several optional development libraries, and functioning venv support are absent. Actual `python3 -m venv /tmp/cache-project-venv-check` failed because ensurepip is unavailable and recommended python3.12-venv. A partial temporary venv was created by that failed check; it is not a project environment.

The first audit command printed an unreliable sudo status because nested shell interpolation consumed the variable. The preserved follow-up audit captures the exit status inside bash correctly. The sudo diagnostic itself was unambiguous in both checks.

No authentication bypass or root login was attempted. Per the request to stop at an administrative blocker, dependency installation and dependent simulator work were stopped. The reusable setup script installs the requested dependencies and creates the Python environment on the native Linux filesystem. Its shell syntax was checked; installation has not run. Requirements are input dependencies, not an exact installed lock; a successful setup generates the lock and package manifest.

## Pending validation and numerical results

No simulator source was cloned, no simulator executable exists, and Tests A–E were not run. There are no architectural statistics, processed numerical results, plots, parser validation, or reproducibility measurements. Empty output directories intentionally contain no fabricated results.

The requested baseline remains a target only: one X86 O3 core, 3 GHz, syscall emulation, classic caches, 32 KiB 8-way L1I/L1D, 512 KiB 8-way L2, 64-byte lines, LRU, Tournament predictor and supported DDR4 memory. No generated gem5 configuration has verified these parameters.

Source mapping, benchmark feasibility, and simulation limitations investigations have not been performed. Build/run/parser scripts, baseline code and microbenchmarks are pending rather than represented by nonfunctional placeholders. Thus this is an interim report, not the completed Stage 0 acceptance report.

## Exact next steps

Open PowerShell, run `wsl -d Ubuntu-24.04`, then in Ubuntu run:

```bash
cd /mnt/c/Users/USER/Downloads/computer_systems_project/cache_predictor_isolation
bash scripts/setup/setup_environment.sh
```

Authenticate directly in that terminal. Once setup succeeds, resume Stage 0: select and pin an official release, clone into `~/cache_predictor_isolation/simulator/gem5`, assess current Linux available memory and conservatively choose build parallelism (initial candidate: four jobs, subject to build memory demands), capture full build logs, implement and verify baseline and Tests A–E, inspect actual stats and source, assess licensed/public application benchmarks, and complete all remaining deliverables. Do not proceed to Stage 1.
