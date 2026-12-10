#!/usr/bin/env bash
# B03-S5: overhead IPC/GIL, estres y cierre de B03.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== validacion B03-S5 =="
python S5_overhead/validar_overhead.py
