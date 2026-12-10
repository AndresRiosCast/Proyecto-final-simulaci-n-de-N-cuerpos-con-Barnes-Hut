# B06-S5 · N de 20k a 200k en WSL2, comunicación vs cómputo y cierre de B06

## Estado: NO VERIFICADO (sin MPI en esta máquina)

## Qué mide
Con 4 ranks, para N de 20 000 a 200 000, 3 pasos:
- `t_force`: **cómputo** del recorrido (repartido).
- `t_comm`: **comunicación** `Allgatherv` de aceleraciones.
- `t_build`, `t_integ`, `t_wall` y porcentajes por fase.

El objetivo del análisis es mostrar que, para N grande, **`t_comm << t_force`**:
sólo se mueven 3·N `double` por paso (24·N bytes), mientras el recorrido es
O(N·log N) con constante alta.

## Cómo se verifica (WSL2/Linux)
```bash
sudo apt-get install -y mpich && make
for N in 20000 40000 80000 200000; do
  mpiexec -n 4 ./bh_mpi --n $N --steps 3 --csv | grep CSV
done
```

## Resultado esperado (NO medido)
- `t_force` domina; `t_comm` típicamente < 5 % del tiempo por paso a estos N.
- El árbol **replicado** implica que cada rango hace la misma construcción
  (coste de build redundante = ×size), aceptable porque build es ~1–2 % del total
  (ver B04-S3/S5).
- Speedup frente a 1 rank < 4× por: (a) build replicado, (b) reparto por count
  no ideal en cúmulos, (c) Allgatherv.

## Limitación reconocida (honesta)
El esquema **árbol replicado + objetivos distribuidos** es correcto y didáctico,
pero **no escala a cientos de miles** como un Barnes-Hut distribuido real (que
reparte también el árbol/pseudopartículas entre ranks). Se documenta como
limitación; la mejora (reparto de árbol) queda como trabajo futuro.

## Cierre de B06
B06 completa a nivel de **código y scripts**: esqueleto MPI con reparto y
`MPI_Wtime` (S1), intercambio por colectivas sin deadlocks (S2), discusión de
balanceo (S3), validación por ranks (S4) y plan de benchmarks 20k–200k (S5).
**Toda la ejecución MPI queda NO VERIFICADO** por falta de `mpicc`/`mpiexec` en
esta máquina Windows; la receta WSL2 está en cada `pruebas.sh`.
