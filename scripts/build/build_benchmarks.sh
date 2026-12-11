#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
mkdir -p "$ROOT/benchmarks/binaries" "$ROOT/experiments/stage0"
for name in hello branch cache; do
  gcc -O2 -static -march=x86-64 -fno-pie -no-pie -fno-if-conversion -fno-if-conversion2 -fno-tree-vectorize "$ROOT/benchmarks/source/$name.c" -o "$ROOT/benchmarks/binaries/$name"
  objdump -d "$ROOT/benchmarks/binaries/$name" > "$ROOT/experiments/stage0/$name.disassembly.txt"
  sha256sum "$ROOT/benchmarks/binaries/$name"
done
