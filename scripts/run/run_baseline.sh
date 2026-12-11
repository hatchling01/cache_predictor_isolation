#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
GEM5="${GEM5:-$HOME/cache_predictor_isolation/simulator/gem5/build/X86/gem5.opt}"
name="${1:?Usage: run_baseline.sh experiment_name workload [workload args]}"
workload="${2:?Missing workload}"
shift 2
[[ "$name" =~ ^[A-Za-z0-9_-]+$ && "$workload" =~ ^(hello|branch|cache)$ ]] || exit 2
out="$ROOT/results/raw/stage0/$name"
[[ ! -e "$out" ]] || { echo "Refusing to overwrite $out"; exit 2; }
mkdir -p "$out"
cd "$ROOT"
cpu=o3
[[ "$name" != A_hello ]] || cpu=timing
/usr/bin/time -v -o "$out/host_time.txt" "$GEM5" --outdir="$out" "$ROOT/configs/baseline/baseline.py" --cpu "$cpu" --binary "$ROOT/benchmarks/binaries/$workload" "$@" > "$out/console.log" 2>&1
grep -q 'STAGE0_EXIT.*code=0' "$out/console.log"
