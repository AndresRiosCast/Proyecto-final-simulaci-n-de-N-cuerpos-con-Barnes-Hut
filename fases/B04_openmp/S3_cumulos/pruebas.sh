#!/usr/bin/env bash
# B04-S3: cumulos densos (Plummer / dos galaxias) y medicion por fase con omp_get_wtime.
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

echo "== S3: distribuciones y tiempos por fase (N=20000, 3 pasos, 4 hilos) =="
for d in 0 1 2; do
  name=$( [ $d = 0 ] && echo uniforme || { [ $d = 1 ] && echo Plummer || echo dos_galaxias; } )
  echo "-- dist=$d ($name) --"
  OMP_SCHEDULE=static "$BIN" --n 20000 --steps 3 --threads 4 --dist $d
done
echo "PASS: B04-S3 cumulos densos y desglose por fase medidos"
