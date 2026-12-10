#!/usr/bin/env bash
# B02-S4: valida casos borde del paquete comun.
set -euo pipefail
cd "$(dirname "$0")/.."
python S4_casos_borde/validar_borde.py
