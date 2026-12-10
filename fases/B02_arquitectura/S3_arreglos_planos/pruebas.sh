#!/usr/bin/env bash
# B02-S3: valida arreglos planos e indices enteros para paralelismo.
set -euo pipefail
cd "$(dirname "$0")/.."
python S3_arreglos_planos/validar_arreglos.py
