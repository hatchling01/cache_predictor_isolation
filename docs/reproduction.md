# Reproduction commands and filesystem layout

Run commands inside the existing `Ubuntu-24.04` WSL2 distribution. Windows entry command: `wsl -d Ubuntu-24.04`. The workspace root in Linux is:

```bash
cd /mnt/c/Users/USER/Downloads/computer_systems_project/cache_predictor_isolation
```

Only scripts, documentation, manifests and experimental outputs reside on the Windows-mounted workspace. Compiler-intensive source/build trees and Python venv reside at `~/cache_predictor_isolation/` on the native Linux filesystem. There is no copy of gem5 source tracked in the project repository. See environment/gem5_version.json for the exact absolute source and executable paths.

Fresh machine or dependency repair:

```bash
bash scripts/setup/setup_environment.sh
```

This uses interactive sudo only for APT packages and uses the exact Python lockfile when available. APT's manifest is environment/ubuntu_packages.txt; installed queried dependencies are in environment/installed_versions.txt. Replaying APT against updated repositories can change system-package revisions; use the recorded Ubuntu release and package manifest or a matching package snapshot when exact system-library reproduction is required. No apt downgrade is performed automatically. Optional GUI, documentation, Capstone and DRAMSys tools are not required by this baseline.

If packages are already installed, non-privileged Python setup can be replayed using:

```bash
SKIP_APT=1 bash scripts/setup/setup_environment.sh
```

Build and record provenance:

```bash
bash scripts/build/build_gem5.sh
bash scripts/build/build_benchmarks.sh
bash scripts/setup/record_environment.sh
python3 scripts/setup/record_simulator.py
python3 scripts/analysis/inspect_source.py
```

The build script clones the official release tag and verifies the full commit SHA. It refuses a modified source worktree. It budgets 4 GiB per compile process, reserves 8 GiB of available memory, caps jobs at four and uses at least one job. Complete output goes to logs/build_gem5.log, including errors. The normal X86 release build also compiles its default Ruby protocol support, but only X86 ISA is enabled and the experiments instantiate classic caches. No unnecessary other ISA target is built.

Run a fresh batch (refuses to overwrite existing experiment directories):

```bash
bash scripts/run/run_stage0.sh
```

For an additional named experiment:

```bash
bash scripts/run/run_baseline.sh additional_branch branch
```

Validate and analyze:

```bash
PY="$HOME/cache_predictor_isolation/.venv/bin/python"
"$PY" -m pytest tests -q
"$PY" scripts/analysis/verify_configs.py
"$PY" scripts/analysis/validate_runs.py
"$PY" scripts/analysis/summarize_stage0.py
```

The summary command exports raw counter tables, derived CSV/JSON metrics and plots from actual stats. Test fixtures contain invented numbers solely to test parsing and are never used in the summary. Preserve raw outputs even when a run fails; choose a new run name for retries and record configuration corrections in the report.

Once all nine runs and metric documentation exist, the combined acceptance/report command is:

```bash
bash scripts/analysis/validate_stage0.sh
```

This records a verification log and generates the final report only after acceptance assertions pass.

The simulator executable can be checked independently:

```bash
"$HOME/cache_predictor_isolation/simulator/gem5/build/X86/gem5.opt" --build-info
```

Local Git excludes simulator trees, generated binaries, venvs, caches, archives and large complete static-libc disassemblies. The small branch-function disassembly and source/configuration/scripts, raw stats, manifests and reports can be tracked. That statement described the historical Stage 0 setup. The clean submission is now published at https://github.com/hatchling01/cache_predictor_isolation; the original development repository remains preserved separately.
