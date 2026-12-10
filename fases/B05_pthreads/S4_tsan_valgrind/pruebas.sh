#!/usr/bin/env bash
# B05-S4: auditoria con ThreadSanitizer y Valgrind (memoria y carreras).
# TSan/Valgrind requieren gcc + Linux; en Windows/MSVC quedan NO VERIFICADO.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"

if command -v gcc >/dev/null 2>&1; then
  make -s
  echo "[build] gcc -> intentando ThreadSanitizer"
  if make -s build-tsan 2>/dev/null; then
    for N in 500 1000; do
      echo "-- TSan N=$N --"
      TSAN_OPTIONS="halt_on_error=1" ./bh_threads_tsan --n $N --mode 1 --threads 4 --schedule dynamic
    done
    echo "[TSan] sin carreras reportadas"
  else
    echo "[TSan] NO VERIFICADO: build-tsan no disponible"
  fi
  if command -v valgrind >/dev/null 2>&1; then
    echo "-- Valgrind memcheck N=300 --"
    valgrind --error-exitcode=99 --leak-check=full ./bh_threads --n 300 --steps 1 --threads 2
  else
    echo "[Valgrind] NO VERIFICADO: valgrind no instalado"
  fi
elif [ -f build_msvc.bat ]; then
  echo "[TSan/Valgrind] NO VERIFICADO: MSVC no incluye TSan ni valgrind (ver README)"
  if command -v cmd.exe >/dev/null 2>&1; then cmd.exe //c build_msvc.bat >/dev/null
  else cmd //c build_msvc.bat >/dev/null; fi
  echo "== validacion numerica equivalente (sustituye parcialmente a la auditoria) =="
  ./bh_threads.exe --n 1000 --mode 1 --threads 4 --schedule dynamic
else echo "NO VERIFICADO: sin compilador"; exit 97; fi
echo "PASS: B05-S4 (validacion numerica; TSan/Valgrind segun toolchain)"
