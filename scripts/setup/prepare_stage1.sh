#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
REF="$HOME/cache_predictor_isolation/simulator/gem5"
NEW="$HOME/cache_predictor_isolation/simulator/gem5-stage1"
for d in patches/stage1 configs/experiments/stage1 benchmarks/source/stage1 tests/stage1 results/raw/stage1 results/processed/stage1 results/figures/stage1 logs/stage1 scripts/analysis/stage1; do mkdir -p "$ROOT/$d"; done
exec > >(tee -a "$ROOT/logs/stage1/preparation.log") 2>&1
[[ "$(git -C "$REF" rev-parse HEAD)" == fed0e07e930fecf1e73dce94dd44e69a5bf70c46 ]]
[[ -z "$(git -C "$REF" status --porcelain)" ]]
echo 'a1b5d72727e85d1edbb1ade52726d24d20a5430d2646c4094b343a63683bf2ea  '"$REF/build/X86/gem5.opt" | sha256sum -c -
sha256sum "$REF/build/X86/gem5.opt" > "$ROOT/logs/stage1/reference_sha256.txt"
if [[ ! -e "$NEW" ]]; then
  git -C "$REF" worktree add -b stage1-instrumentation "$NEW" HEAD
  cp -a --reflink=auto "$REF/build" "$NEW/build"
fi
git -C "$REF" worktree list
