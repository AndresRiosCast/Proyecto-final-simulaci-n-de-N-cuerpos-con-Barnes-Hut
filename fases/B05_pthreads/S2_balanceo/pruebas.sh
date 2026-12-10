#!/usr/bin/env bash
# B05-S2: balanceo dinamico para distribuciones desbalanceadas (contador atomico).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"

BIN="./bh_threads"
if command -v gcc >/dev/null 2>&1; then make -s
elif [ -f build_msvc.bat ]; then
  if command -v cmd.exe >/dev/null 2>&1; then cmd.exe //c build_msvc.bat >/dev/null
  else cmd //c build_msvc.bat >/dev/null; fi
  BIN="./bh_threads.exe"
else echo "NO VERIFICADO: sin compilador"; exit 97; fi

echo "== S2: static vs dynamic (N=20000, 3 pasos), uniforme y cumulo Plummer =="
for d in 0 1; do
  name=$( [ $d = 0 ] && echo uniforme || echo Plummer )
  for s in static dynamic; do
    for th in 1 4; do
      echo -n "[dist=$d($name) sched=$s t=$th] "
      "$BIN" --n 20000 --steps 3 --threads $th --schedule $s --dist $d --csv | grep CSV
    done
  done
done
echo "PASS: B05-S2 balanceo estatico vs dinamico medido"
