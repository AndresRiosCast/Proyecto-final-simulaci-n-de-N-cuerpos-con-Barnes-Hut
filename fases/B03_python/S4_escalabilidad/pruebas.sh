#!/usr/bin/env bash
# B03-S4: validacion vs oraculo y escalabilidad N=20k..80k.
# (N=200k se ejecuta aparte; ver README.)
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== validacion B03-S4 =="
python S4_escalabilidad/validar_escalabilidad.py
