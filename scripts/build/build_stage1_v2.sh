#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
REF="$HOME/cache_predictor_isolation/simulator/gem5"
SRC="$ROOT/benchmarks/source/stage1"
BIN="$ROOT/benchmarks/binaries/stage1/directed_v2"
exec > >(tee "$ROOT/logs/stage1/directed_v2_build.log") 2>&1
gcc -O2 -static -march=x86-64 -fno-pie -no-pie -fno-if-conversion -fno-if-conversion2 -fno-tree-vectorize -I"$REF/include" "$SRC/directed_v2.c" "$SRC/nested_v2.S" "$REF/util/m5/src/abi/x86/m5op.S" -o "$BIN"
nm -n -S "$BIN" > "$ROOT/logs/stage1/directed_v2_symbols.txt"
objdump --disassemble=nested_v2 "$BIN" > "$ROOT/logs/stage1/nested_v2.disassembly.txt"
for mode in G H; do "$BIN" "$mode" native > "$ROOT/logs/stage1/native/${mode}_v2.txt"; done
sha256sum "$BIN"
