#!/usr/bin/env bash
# B05-S3: integracion leapfrog y medicion de tiempos por fase.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"

BIN="./bh_threads"
if command -v gcc >/dev/null 2>&1; then make -s
elif [ -f build_msvc.bat ]; then
  if command -v cmd.exe >/dev/null 2>&1; then cmd.exe //c build_msvc.bat >/dev/null
  else cmd //c build_msvc.bat >/dev/null; fi
  BIN="./bh_threads.exe"
else echo "NO VERIFICADO: sin compilador"; exit 97; fi

echo "== S3: leapfrog con conservacion de energia (N=2000, 10 pasos, 4 hilos) =="
"$BIN" --n 2000 --steps 10 --threads 4 --schedule static

echo "== S3: tiempos por fase a mayor N (N=20000, 3 pasos) =="
"$BIN" --n 20000 --steps 3 --threads 4 --schedule dynamic

echo "PASS: B05-S3 integracion leapfrog y fases medidas"
