#!/usr/bin/env bash
# B03-S2: particionado y balanceo dinamico con distribuciones desbalanceadas.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== validacion B03-S2 =="
python S2_particionado/validar_particion.py
