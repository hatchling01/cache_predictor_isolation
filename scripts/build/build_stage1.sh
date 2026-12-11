#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
SRC="${GEM5_STAGE1_SOURCE:-$HOME/cache_predictor_isolation/simulator/gem5-stage1}"
exec > >(tee -a "$ROOT/logs/stage1/build.log") 2>&1
cd "$SRC"
echo "Stage 1 source: $SRC"
scons build/X86/gem5.opt -j 4
build/X86/gem5.opt --build-info > "$ROOT/logs/stage1/build_info.txt"
