#!/usr/bin/env bash
# B06-S3: balanceo de carga ante distribuciones concentradas o desbalanceadas.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"

if ! command -v mpicc >/dev/null 2>&1 || ! command -v mpiexec >/dev/null 2>&1; then
  cat <<'EOF'
NO VERIFICADO: no hay mpicc/mpiexec en esta maquina (Windows sin MPI).
Ejecutar en WSL2/Linux:
  sudo apt-get install -y mpich && make
  mpiexec -n 4 ./bh_mpi --n 20000 --steps 3 --dist 0   # uniforme (balanceado)
  mpiexec -n 4 ./bh_mpi --n 20000 --steps 3 --dist 1   # cumulo (desbalanceado)
El reparto actual es por NUMERO de cuerpos (igual count). Mejora pendiente:
repartir por COSTE estimado (Morton/celdas) para distribuciones concentradas.
EOF
  exit 0
fi

make -s
echo "== S3: uniforme vs cumulo con 4 ranks (mismo N) =="
echo "-- uniforme --";  mpiexec -n 4 ./bh_mpi --n 20000 --steps 3 --dist 0
echo "-- cumulo --";    mpiexec -n 4 ./bh_mpi --n 20000 --steps 3 --dist 1
echo "PASS: B06-S3 reparto por numero de cuerpos medido (mejora por coste pendiente)"
