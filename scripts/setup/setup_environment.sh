#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
mkdir -p "$ROOT/logs"
exec > >(tee -a "$ROOT/logs/setup_environment.log") 2>&1
source /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 ]] || { echo 'Expected audited Ubuntu 24.04 environment'; exit 1; }
if [[ "${SKIP_APT:-0}" != 1 ]]; then
  sudo apt-get update
  sudo apt-get install -y build-essential git scons python3-dev python3-venv python3.12-venv python3-pip zlib1g-dev libboost-all-dev libprotobuf-dev protobuf-compiler libprotoc-dev libhdf5-dev m4 pkg-config libpng-dev libelf-dev libgoogle-perftools-dev libzstd-dev
fi
NATIVE_ROOT="$HOME/cache_predictor_isolation"
mkdir -p "$NATIVE_ROOT"
[[ -x "$NATIVE_ROOT/.venv/bin/pip" ]] || python3 -m venv "$NATIVE_ROOT/.venv"
requirements="$ROOT/environment/requirements.txt"
[[ ! -s "$ROOT/environment/requirements.lock.txt" ]] || requirements="$ROOT/environment/requirements.lock.txt"
"$NATIVE_ROOT/.venv/bin/python" -m pip install -r "$requirements"
"$NATIVE_ROOT/.venv/bin/python" -m pip freeze > "$ROOT/environment/requirements.lock.txt"
dpkg-query -W > "$ROOT/environment/ubuntu_packages.txt"
{ gcc --version; g++ --version; make --version; scons --version; git --version; "$NATIVE_ROOT/.venv/bin/python" --version; } > "$ROOT/environment/installed_versions.txt"
"$NATIVE_ROOT/.venv/bin/python" "$ROOT/scripts/setup/verify_environment.py"
echo 'Dependencies installed and Python imports verified.'
