#!/usr/bin/env bash
# B06-S2: intercambio de informacion (estado + aceleraciones) sin deadlocks.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"

if ! command -v mpicc >/dev/null 2>&1 || ! command -v mpiexec >/dev/null 2>&1; then
  cat <<'EOF'
NO VERIFICADO: no hay mpicc/mpiexec en esta maquina (Windows sin MPI).
Ejecutar en WSL2/Linux:
  sudo apt-get install -y mpich && make
  mpiexec -n 2 ./bh_mpi --n 4000 --mode 1 --theta 0
  mpiexec -n 8 ./bh_mpi --n 4000 --mode 1 --theta 0
El modo validate usa MPI_Bcast + MPI_Allgatherv (solo colectivas, sin deadlock).
EOF
  exit 0
fi

make -s
echo "== S2: 2 vs 8 ranks, theta=0 (el resultado debe coincidir con el oraculo) =="
mpiexec -n 2 ./bh_mpi --n 4000 --mode 1 --theta 0
mpiexec -n 8 ./bh_mpi --n 4000 --mode 1 --theta 0
echo "PASS: B06-S2 intercambio por colectivas sin deadlock"
