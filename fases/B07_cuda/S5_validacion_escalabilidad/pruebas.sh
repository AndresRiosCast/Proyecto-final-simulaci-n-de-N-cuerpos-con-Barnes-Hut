#!/usr/bin/env bash
# B07-S5: validaciÃ³n numÃ©rica y escalabilidad GPU 20k-200k + cierre.
set -euo pipefail
export PYTHONUTF8=1
DIR="$(cd "$(dirname "$0")" && pwd)"; cd "$DIR"
PY=python; command -v python >/dev/null 2>&1 || PY=python3
"$PY" validar_escalabilidad_gpu.py
