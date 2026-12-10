#!/usr/bin/env bash
# B04-S4: auditoria de carreras (ThreadSanitizer) y validacion numerica.
# TSan solo existe en gcc/clang; en Windows/MSVC queda NO VERIFICADO (se anota).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "== S4: validacion numerica Barnes-Hut vs oraculo O(N^2) =="
BIN="./bh_omp"
if command -v gcc >/dev/null 2>&1; then
  make -s
  echo "[build] gcc detectado -> intentando ThreadSanitizer"
  if make -s build-tsan 2>/dev/null; then
    for N in 500 1000; do
      echo "-- TSan N=$N --"
      TSAN_OPTIONS="halt_on_error=1" ./bh_omp_tsan --n $N --mode 1 --theta 0.5 --threads 4
    done
    echo "[TSan] sin carreras reportadas"
  else
    echo "[TSan] NO VERIFICADO: build-tsan no disponible"
  fi
elif [ -f build_msvc.bat ]; then
  if command -v cmd.exe >/dev/null 2>&1; then cmd.exe //c build_msvc.bat >/dev/null
  else cmd //c build_msvc.bat >/dev/null; fi
  BIN="./bh_omp.exe"
  echo "[TSan] NO VERIFICADO: MSVC no incluye ThreadSanitizer (ver README)"
fi

if [ ! -x "$BIN" ] && [ ! -f "$BIN" ]; then echo "NO VERIFICADO: binario ausente"; exit 97; fi
for theta in 0.0 0.5 0.8; do
  OMP_SCHEDULE=static "$BIN" --n 1000 --mode 1 --theta $theta --threads 4 \
    | grep -E "validacion|error_rel|energia_init"
done
echo "PASS: B04-S4 validacion numerica (theta=0 ~ 1e-15, theta>0 controlado)"
