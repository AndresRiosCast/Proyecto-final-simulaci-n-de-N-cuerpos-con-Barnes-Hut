#!/usr/bin/env bash
# B06-S1: esqueleto MPI, reparto inicial de cuerpos y tiempos con MPI_Wtime().
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"

if ! command -v mpicc >/dev/null 2>&1 || ! command -v mpiexec >/dev/null 2>&1; then
  cat <<'EOF'
NO VERIFICADO: no hay mpicc/mpiexec en esta maquina (Windows sin MPI).
Ejecutar en WSL2/Linux:
  sudo apt-get install -y mpich
  make
  mpiexec -n 4 ./bh_mpi --n 2000 --mode 1 --theta 0.5
EOF
  exit 0
fi

make -s
echo "== S1: reparto inicial y validacion numerica con MPI (4 ranks) =="
mpiexec -n 4 ./bh_mpi --n 2000 --mode 1 --theta 0.5
echo "== S1: tiempos por fase con MPI_Wtime (N=20000, 3 pasos) =="
mpiexec -n 4 ./bh_mpi --n 20000 --steps 3 --theta 0.5
echo "PASS: B06-S1 esqueleto MPI, reparto y MPI_Wtime"
