#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
case "${1:-}" in
    ownership-probe)
        [[ $# == 1 ]] || exit 2
        exec python3 "$root/scripts/analysis/stage2b_ownership_probe.py" ;;
    ownership-restore)
        shift
        exec python3 "$root/scripts/run/stage2b_ownership.py" "$@" ;;
    isolation-restore)
        shift
        exec python3 "$root/scripts/run/stage2b_isolation.py" "$@" ;;
    *)
        echo 'Supported: ownership-probe; ownership-restore --label NEW_LABEL; isolation-restore [--mode P0/P0M/P1/P2/P3]. Restore launchers accept --root-kvm.' >&2
        exit 2 ;;
esac
