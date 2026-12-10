#!/usr/bin/env bash
# B06-S5: pruebas N=20k..200k en WSL2, comunicacion vs computo y cierre de B06.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"

if ! command -v mpicc >/dev/null 2>&1 || ! command -v mpiexec >/dev/null 2>&1; then
  cat <<'EOF'
NO VERIFICADO: no hay mpicc/mpiexec en esta maquina (Windows sin MPI).
Ejecutar en WSL2/Linux:
  sudo apt-get install -y mpich && make
  for N in 20000 40000 80000 200000; do
    mpiexec -n 4 ./bh_mpi --n $N --steps 3 --csv | grep CSV
  done
La salida separa t_force (computo) y t_comm (Allgatherv) para el analisis.
EOF
  exit 0
fi

make -s
echo "== S5: escalabilidad N=20k..200k con 4 ranks (3 pasos) =="
for N in 20000 40000 80000 200000; do
  echo -n "[N=$N] "; mpiexec -n 4 ./bh_mpi --n $N --steps 3 --csv | grep CSV
done
echo "PASS: B06-S5 escalabilidad y comunicacion vs computo"
