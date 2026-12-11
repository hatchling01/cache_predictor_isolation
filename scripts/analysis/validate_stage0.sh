#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
PY="$HOME/cache_predictor_isolation/.venv/bin/python"
cd "$ROOT"
exec > >(tee "$ROOT/logs/final_validation.log") 2>&1
for script in scripts/setup/*.sh scripts/build/*.sh scripts/run/*.sh scripts/analysis/*.sh; do bash -n "$script"; done
"$PY" -m compileall -q configs/baseline scripts tests
"$PY" -m pytest tests -q
"$PY" scripts/setup/record_simulator.py
"$PY" scripts/analysis/verify_configs.py
"$PY" scripts/analysis/validate_runs.py
"$PY" scripts/analysis/review_warnings.py
"$PY" scripts/analysis/summarize_stage0.py
"$PY" scripts/analysis/write_report.py
