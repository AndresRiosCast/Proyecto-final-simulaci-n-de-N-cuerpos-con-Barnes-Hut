#!/usr/bin/env bash
# B02-S1: valida separacion de modulos y equivalencia con el oraculo.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== autochequeos por modulo =="
for m in parametros particionado arbol recorrido integracion morton; do
  python -c "from comun import $m; print($m._autochequeo())"
done

echo "== validacion B02-S1 =="
python S1_modulos/validar_modulos.py
