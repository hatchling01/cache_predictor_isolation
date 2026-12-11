#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
run() { bash "$ROOT/scripts/run/run_baseline.sh" "$@"; }
run A_hello hello
run B_hello_o3 hello
run C_branch branch
run D_cache_8KiB cache 128
run D_cache_128KiB cache 2048
run D_cache_2MiB cache 32768
for i in 1 2 3; do run "E_branch_$i" branch; done
