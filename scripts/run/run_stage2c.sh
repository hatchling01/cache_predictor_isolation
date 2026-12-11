#!/usr/bin/env bash
# Run from WSL with the existing validated executable. Plans refuse overwrites.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
if [[ $# != 1 ]]; then echo "Usage: $0 PLAN.json" >&2; exit 2; fi
exec python3 "$ROOT/scripts/analysis/stage2c/experiment.py" --plan "$1"
