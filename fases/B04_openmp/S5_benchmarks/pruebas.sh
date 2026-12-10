#!/usr/bin/env bash
# B04-S5: benchmarks reales N=20k..200k, diagnostico y cierre de B04.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

BIN="./bh_omp"
if command -v gcc >/dev/null 2>&1; then make -s
elif [ -f build_msvc.bat ]; then
  if command -v cmd.exe >/dev/null 2>&1; then cmd.exe //c build_msvc.bat >/dev/null
  else cmd //c build_msvc.bat >/dev/null; fi
  BIN="./bh_omp.exe"
else echo "NO VERIFICADO: sin compilador"; exit 97; fi

echo "== S5: escalabilidad 1 vs 4 hilos, 3 pasos (20k/40k/80k) =="
export OMP_SCHEDULE=static
for n in 20000 40000 80000; do
  echo "-- N=$n --"
  echo -n "[t=1] "; "$BIN" --n $n --steps 3 --threads 1 --csv | grep CSV
  echo -n "[t=4] "; "$BIN" --n $n --steps 3 --threads 4 --csv | grep CSV
done
echo "== S5: N=200000 (2 pasos) =="
echo -n "[t=1] "; "$BIN" --n 200000 --steps 2 --threads 1 --csv | grep CSV
echo -n "[t=4] "; "$BIN" --n 200000 --steps 2 --threads 4 --csv | grep CSV
echo "PASS: B04-S5 benchmarks 20k-200k medidos"
