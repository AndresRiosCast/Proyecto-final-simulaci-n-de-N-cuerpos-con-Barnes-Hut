#!/usr/bin/env bash
# B07-S4: auditorÃ­a de memoria/carreras (compute-sanitizer NO VERIFICADO + CUDASIM).
set -euo pipefail
export PYTHONUTF8=1
DIR="$(cd "$(dirname "$0")" && pwd)"; cd "$DIR"
PY=python; command -v python >/dev/null 2>&1 || PY=python3
"$PY" validar_sanitizer.py
