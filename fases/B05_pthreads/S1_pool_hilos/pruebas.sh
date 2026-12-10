#!/usr/bin/env bash
# B05-S1: pool de hilos, sincronizacion sin deadlocks y particionado de trabajo.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"

BIN="./bh_threads"
if command -v gcc >/dev/null 2>&1; then
  echo "[build] gcc -pthread (pthreads reales)"
  make -s
elif [ -f build_msvc.bat ]; then
  echo "[build] MSVC (sin pthreads -> CreateThread, mismo algoritmo)"
  if command -v cmd.exe >/dev/null 2>&1; then cmd.exe //c build_msvc.bat >/dev/null
  else cmd //c build_msvc.bat >/dev/null; fi
  BIN="./bh_threads.exe"
else echo "NO VERIFICADO: sin compilador"; exit 97; fi

echo "== S1: validacion numerica con hilos (BH vs oraculo O(N^2)) =="
"$BIN" --n 1000 --mode 1 --threads 4 --schedule static

echo "== S1: particionado contiguo [lo,hi) y join sin deadlock (N=2000, 4 hilos) =="
"$BIN" --n 2000 --steps 5 --threads 4 --schedule static

echo "PASS: B05-S1 pool de hilos, join sin deadlock y particionado OK"
