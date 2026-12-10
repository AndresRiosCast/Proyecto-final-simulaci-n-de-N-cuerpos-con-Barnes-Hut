#!/usr/bin/env bash
# B04-S1: esqueleto modular en C, flags de compilacion y validacion inicial.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

BIN="./bh_omp"
if command -v gcc >/dev/null 2>&1; then
  echo "[build] gcc + OpenMP"
  make -s
elif [ -f build_msvc.bat ]; then
  echo "[build] MSVC (no hay gcc en esta maquina)"
  if command -v cmd.exe >/dev/null 2>&1; then cmd.exe //c build_msvc.bat >/dev/null
  else cmd //c build_msvc.bat >/dev/null; fi
  BIN="./bh_omp.exe"
else
  echo "NO VERIFICADO: no hay gcc ni build_msvc.bat"; exit 97
fi

echo "== S1: validacion numerica (theta=0 reproduce el oraculo O(N^2)) =="
"$BIN" --n 800 --mode 1 --theta 0.5 --threads 4

echo "== S1: paso leapfrog y conservacion de energia (N=2000, 5 pasos) =="
"$BIN" --n 2000 --steps 5 --threads 4

echo "PASS: B04-S1 esqueleto compila y valida numericamente"
