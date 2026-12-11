#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
SRC="$HOME/cache_predictor_isolation/simulator/gem5"
mkdir -p "$(dirname "$SRC")" "$ROOT/logs"
exec > >(tee -a "$ROOT/logs/build_gem5.log") 2>&1
if [[ ! -d "$SRC/.git" ]]; then
  git clone --depth 1 --branch v26.0.0.0 https://github.com/gem5/gem5.git "$SRC"
fi
cd "$SRC"
[[ "$(git rev-parse HEAD)" == fed0e07e930fecf1e73dce94dd44e69a5bf70c46 ]] || { echo 'Unexpected source commit'; exit 1; }
[[ -z "$(git status --porcelain)" ]] || { echo 'Source modifications present'; exit 1; }
# Reserve 8 GiB and budget 4 GiB per compile process; cap at four jobs.
available_kib=$(awk '/MemAvailable:/{print $2}' /proc/meminfo)
jobs=$(( (available_kib - 8*1024*1024) / (4*1024*1024) ))
(( jobs >= 1 )) || jobs=1
(( jobs <= 4 )) || jobs=4
echo "Build jobs=$jobs; MemAvailable_kib=$available_kib"
scons build/X86/gem5.opt -j "$jobs"
build/X86/gem5.opt --build-info
