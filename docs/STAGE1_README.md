# Stage 1 entry point and reproduction

Stage 0 files remain unchanged. Current Stage 1 findings are in `reports/STAGE1_REPORT.md` and acceptance is in `reports/STAGE1_STATUS.json`. Read the report's population definitions and limitations before interpreting counts as pollution or performance cost.

Use Ubuntu-24.04 under WSL2 and the Stage 0 Python environment. From the Windows project root inside Ubuntu:

```bash
cd /mnt/c/Users/USER/Downloads/computer_systems_project/cache_predictor_isolation
bash scripts/setup/prepare_stage1.sh
python3 scripts/build/apply_stage1_patch.py
bash scripts/build/build_stage1.sh
bash scripts/build/build_stage1_benchmarks.sh
bash scripts/build/build_stage1_v2.sh
bash scripts/setup/fetch_stage1_apps.sh
python3 scripts/build/build_stage1_apps.py
python3 scripts/setup/stage1_config.py
```

The patch installer verifies all ten final source hashes, leaves an already matching installation untouched, and otherwise requires a clean pinned upstream worktree. Historical generator/refinement scripts are retained as development evidence; do not use the initial generator alone to reproduce the final observer. The complete saved patch is identified by `patches/stage1/current.json`. `scripts/build/verify_stage1_patch.py` actually reconstructs and hashes that source. To build the reconstructed tree independently:

```bash
GEM5_STAGE1_SOURCE="$HOME/cache_predictor_isolation/simulator/gem5-stage1-rebuild-check" bash scripts/build/build_stage1.sh
```

The initial Stage 1 build reused copies of unchanged Stage 0 build objects, never hard links. Observer-dependent translation units were rebuilt after source freeze. Source-only clean patch reconstruction is checked; a second complete fresh compilation of the reconstructed tree is not claimed.

Fresh experiment batches (refuse to overwrite prior directories):

```bash
bash scripts/run/run_stage1.sh probe --label probe_hello_v2
bash scripts/run/run_stage1.sh equivalence
bash scripts/run/run_stage1.sh directed
bash scripts/run/run_stage1.sh directed_v2
bash scripts/run/run_stage1.sh applications
```

On an existing completed workspace, preserve these output directories and choose new run names or a separate experiment workspace when intentionally repeating. The failed first probe and original negative G/H intent checks are retained; the final checks use A-F v1 plus G/H v2, explicitly labeled. `run.py` records source commit, patch fingerprint, executable/benchmark/config hashes, arguments, seed, command, mode, output path, exit status, host timing and trace sizes for every attempt. Source versions for the three MiBench programs and their input hashes are recorded in `benchmarks/source/stage1/application_sources.json`.

Analysis and final validation:

```bash
PY="$HOME/cache_predictor_isolation/.venv/bin/python"
"$PY" -m pytest tests/stage1 -q
"$PY" scripts/analysis/stage1/validate_native_apps.py
"$PY" scripts/analysis/stage1/validate_v2_native.py
"$PY" scripts/analysis/stage1/validate_equivalence.py
"$PY" scripts/analysis/stage1/analyze_stage1.py
# This original intent check deliberately preserves negative G/H v1 findings:
"$PY" scripts/analysis/stage1/validate_directed.py
"$PY" scripts/analysis/stage1/validate_directed_v2.py
"$PY" scripts/analysis/stage1/post_squash_effects.py
"$PY" scripts/analysis/stage1/figures.py
"$PY" scripts/build/verify_stage1_patch.py
"$PY" scripts/analysis/stage1/check_outputs.py
"$PY" scripts/analysis/stage1/software_checks.py
"$PY" scripts/analysis/stage1/write_report.py
```

The original directed intent command exits nonzero for its documented negative findings; do not conceal or turn that into an unconditional success. The v2 validation combines successful original cases with the measured corrected G/H cases. Cached trace analyses are keyed by source-code and uncompressed-trace hashes.

Raw `.jsonl.gz` event streams are retained locally under `results/raw/stage1/`; the complete path/size/SHA256 inventory is `results/processed/stage1/trace_storage.json`. Large streams are excluded from Git by a Stage 1-local ignore file. Statistics, configurations, consoles, manifests, source patches, analysis tables, diagrams and reports remain tracked. Compression is lossless, verified against the original uncompressed digest; trace compression time is excluded from measured simulator host wall time.

Host overhead has one trial per workload/variant and is subject to host/cache/ordering variation. It is not a statistical performance claim. Application runs are whole-program feasibility checks; directed runs have distinct initialization, warm-up, ROI and termination populations. No predictor isolation, new replacement policy, mitigation or Stage 2 work is performed.
