#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
DEST="$HOME/cache_predictor_isolation/benchmarks/mibench-git"
exec > >(tee -a "$ROOT/logs/stage1/application_setup.log") 2>&1
if [[ ! -d "$DEST/.git" ]]; then
  git clone --depth 1 --filter=blob:none --sparse https://github.com/embecosm/mibench.git "$DEST"
fi
git -C "$DEST" sparse-checkout set automotive/qsort network/dijkstra network/patricia
expected=0f3cbcf6b3d589a2b0753cfb9289ddf40b6b9ed8
if [[ "$(git -C "$DEST" rev-parse HEAD)" != "$expected" ]]; then
  [[ -z "$(git -C "$DEST" status --porcelain)" ]] || { echo 'Source changes present'; exit 1; }
  git -C "$DEST" fetch --depth 1 origin "$expected"
  git -C "$DEST" checkout --detach "$expected"
fi
git -C "$DEST" rev-parse HEAD
find "$DEST/automotive/qsort" "$DEST/network/dijkstra" "$DEST/network/patricia" -maxdepth 1 -type f
