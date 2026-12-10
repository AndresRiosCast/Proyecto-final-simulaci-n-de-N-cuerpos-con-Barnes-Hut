#!/usr/bin/env bash
# B05-S5: comparativa OpenMP (B04) vs pthreads y cierre de B05.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"

BIN="./bh_threads"
if command -v gcc >/dev/null 2>&1; then make -s
elif [ -f build_msvc.bat ]; then
  if command -v cmd.exe >/dev/null 2>&1; then cmd.exe //c build_msvc.bat >/dev/null
  else cmd //c build_msvc.bat >/dev/null; fi
  BIN="./bh_threads.exe"
else echo "NO VERIFICADO: sin compilador"; exit 97; fi

echo "== S5: escalabilidad pthreads (static) 1 vs 4 hilos, 3 pasos =="
for n in 20000 40000 80000; do
  echo -n "[N=$n t=1] "; "$BIN" --n $n --steps 3 --threads 1 --schedule static --csv | grep CSV
  echo -n "[N=$n t=4] "; "$BIN" --n $n --steps 3 --threads 4 --schedule static --csv | grep CSV
done
echo "Compara esta tabla con B04-openmp/S5_benchmarks/README.md (misma maquina)."
echo "PASS: B05-S5 comparativa y cierre medidos"
