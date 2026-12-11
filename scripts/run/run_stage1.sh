#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
test "$#" -gt 0 || { echo 'Choose probe, equivalence, directed, or applications'; exit 2; }
exec "$HOME/cache_predictor_isolation/.venv/bin/python" "$ROOT/scripts/analysis/stage1/run.py" "$@"
