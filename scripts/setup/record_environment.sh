#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
exec > >(tee "$ROOT/logs/dependency_verification.log") 2>&1
dpkg --audit
dpkg-query -W build-essential gcc g++ make git scons python3 python3-dev python3-venv python3.12-venv python3-pip zlib1g-dev libboost-all-dev libprotobuf-dev protobuf-compiler libprotoc-dev libhdf5-dev m4 pkg-config libpng-dev libelf-dev libgoogle-perftools-dev libzstd-dev | tee "$ROOT/environment/installed_versions.txt"
"$HOME/cache_predictor_isolation/.venv/bin/python" "$ROOT/scripts/setup/verify_environment.py"
SRC="$HOME/cache_predictor_isolation/simulator/gem5"
git -C "$SRC" status --porcelain
git -C "$SRC" rev-parse HEAD
gcc --version | head -1
g++ --version | head -1
scons --version | head -3
python3-config --includes
pkg-config --modversion zlib libzstd hdf5 protobuf
objdump --disassemble=branches "$ROOT/benchmarks/binaries/branch" | tee "$ROOT/experiments/stage0/branch_function.disassembly.txt"
for name in hello branch; do
  "$ROOT/benchmarks/binaries/$name"
done
for count in 128 2048 32768; do "$ROOT/benchmarks/binaries/cache" "$count"; done
sha256sum "$ROOT"/benchmarks/binaries/* > "$ROOT/environment/benchmark_sha256.txt"
