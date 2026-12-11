#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
REF="$HOME/cache_predictor_isolation/simulator/gem5"
BIN="$ROOT/benchmarks/binaries/stage1"
SRC="$ROOT/benchmarks/source/stage1"
mkdir -p "$BIN" "$ROOT/logs/stage1/native"
exec > >(tee "$ROOT/logs/stage1/benchmark_build.log") 2>&1
python3 "$SRC/generate_paths.py"
gcc -O2 -static -march=x86-64 -fno-pie -no-pie -fno-if-conversion -fno-if-conversion2 -fno-tree-vectorize -I"$REF/include" "$SRC/directed.c" "$SRC/paths.S" "$REF/util/m5/src/abi/x86/m5op.S" -o "$BIN/directed"
nm -n -S "$BIN/directed" > "$ROOT/logs/stage1/directed_symbols.txt"
objdump --disassemble=kernel "$BIN/directed" > "$ROOT/logs/stage1/directed_kernel.disassembly.txt"
for mode in A B C D E F G H; do "$BIN/directed" "$mode" native > "$ROOT/logs/stage1/native/$mode.txt"; done
sha256sum "$BIN/directed"
