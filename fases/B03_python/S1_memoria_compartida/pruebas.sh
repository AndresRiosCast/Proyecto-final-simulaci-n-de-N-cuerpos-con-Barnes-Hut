#!/usr/bin/env bash
# B03-S1: memoria compartida y evitación de copias entre procesos.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== autochequeo de memoria compartida =="
python -c "from nucleo import memoria_compartida as m; print(m._autochequeo())"

echo "== validacion B03-S1 =="
python S1_memoria_compartida/validar_memoria.py
