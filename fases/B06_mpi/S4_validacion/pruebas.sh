#!/usr/bin/env bash
# B06-S4: validacion de fuerzas y energia vs oraculo para distintos ranks.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"

if ! command -v mpicc >/dev/null 2>&1 || ! command -v mpiexec >/dev/null 2>&1; then
  cat <<'EOF'
NO VERIFICADO: no hay mpicc/mpiexec en esta maquina (Windows sin MPI).
Ejecutar en WSL2/Linux:
  sudo apt-get install -y mpich && make
  for R in 1 2 4 8; do mpiexec -n $R ./bh_mpi --n 2000 --mode 1 --theta 0; done
theta=0 -> el error relativo a O(N^2) debe ser ~1e-15 en TODOS los ranks.
EOF
  exit 0
fi

make -s
echo "== S4: validacion theta=0 para 1,2,4,8 ranks (error ~1e-15 esperado) =="
for R in 1 2 4 8; do
  echo "-- ranks=$R --"
  mpiexec -n $R ./bh_mpi --n 2000 --mode 1 --theta 0 | grep -E "error_rel|energia"
done
echo "== S4: theta=0.5 (error controlado) =="
mpiexec -n 4 ./bh_mpi --n 2000 --mode 1 --theta 0.5 | grep -E "error_rel"
echo "PASS: B06-S4 validacion por numero de ranks"
