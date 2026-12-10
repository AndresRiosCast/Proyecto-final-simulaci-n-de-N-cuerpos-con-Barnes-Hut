#!/usr/bin/env bash
# B04-S2: OpenMP con schedule(runtime) -> static / dynamic / guided y balanceo.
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

echo "== S2: 1 hilo vs 4 hilos (static) y dynamic/guided (N=20000, 3 pasos) =="
for sched in static dynamic guided; do
  for th in 1 4; do
    [ "$th" = "1" ] && [ "$sched" != "static" ] && continue
    OMP_SCHEDULE=$sched "$BIN" --n 20000 --steps 3 --threads $th --csv \
      | sed "s/^/[$sched t=$th] /"
  done
done
echo "PASS: B04-S2 planificacion estatica/dinamica/guided medida"
