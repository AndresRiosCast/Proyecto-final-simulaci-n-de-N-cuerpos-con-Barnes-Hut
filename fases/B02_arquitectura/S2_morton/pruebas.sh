#!/usr/bin/env bash
# B02-S2: valida curvas de Morton y mejora de localidad espacial.
set -euo pipefail
cd "$(dirname "$0")/.."
python -c "from comun import morton; print(morton._autochequeo())"
python S2_morton/validar_morton.py
