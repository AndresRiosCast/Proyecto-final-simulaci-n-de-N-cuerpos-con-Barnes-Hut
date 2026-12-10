# B06-S3 · Balanceo de carga ante distribuciones concentradas

## Estado: NO VERIFICADO (sin MPI en esta máquina)

## Reparto actual (por número de cuerpos)
El esqueleto reparte `[lo,hi)` por **count** contiguo:
```
counts[r] = n/size (+1 si r < n%size)
```
Es **perfecto para distribuciones uniformes** (trabajo por cuerpo parecido), pero
**desbalanceado para cúmulos**: en Plummer, unos rangos caen en la zona densa
(más aceptaciones fallidas de theta → más trabajo) y otros en la cola dispersa.

## Mejora pendiente (documentada, no implementada aún)
Repartir por **coste estimado** en vez de por count:
- ordenar por **curva de Morton (Z-order)** (ya prevista en B02-S2) para
  localidad, y
- asignar a cada rango un bloque con **número de cuerpos** tal que el **trabajo
  estimado** (p. ej. coste ~ Σ profundidad de hoja / nº de aceptaciones) sea
  equilibrado, o
- reparto **cíclico por bloques** con `MPI_Alltoall` de reasignación.

Alternativa más simple: **dynamic target assignment** — repartir en más bloques
que rangos y usar una cola; en MPI se implementa con `Master/Worker` (rango 0
reparte bloques con `Send`/`Recv`), pero eso introduce punto a punto y posibles
deadlocks que aquí se evitaban deliberadamente.

## Cómo se verifica (WSL2/Linux)
```bash
sudo apt-get install -y mpich && make
mpiexec -n 4 ./bh_mpi --n 20000 --steps 3 --dist 0   # uniforme (balanceado)
mpiexec -n 4 ./bh_mpi --n 20000 --steps 3 --dist 1   # cúmulo (desbalanceado)
```
Comparar `t_force` vs `t_wall`: en el cúmulo, si un rango acapara trabajo, el
`t_wall` se acerca al del rango más cargado (efecto cola).

## Resultado esperado (NO medido)
- Uniforme: reparto casi ideal.
- Cúmulo: desbalance visible (peor speedup), lo que **motiva** la mejora por
  coste. La mejora se deja como **trabajo futuro** explícito, no como resultado.

> **NO VERIFICADO**: sin MPI local no se midió; se documenta el diseño y la ruta
> de mejora sin inventar cifras.
