#!/usr/bin/env bash
set -euo pipefail
python ../../B03_python/S4_validacion/validar_escalabilidad.py --help 2>/dev/null || true
echo "Simulacro: use --theta, --epsilon, --n y semilla en el ejecutable elegido."
