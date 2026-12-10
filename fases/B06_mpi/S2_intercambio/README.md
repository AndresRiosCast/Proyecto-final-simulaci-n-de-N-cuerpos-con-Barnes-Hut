# B06-S2 · Intercambio de información y ausencia de deadlocks

## Estado: NO VERIFICADO (sin MPI en esta máquina)
Sin `mpicc`/`mpiexec` en Windows; compilación/ejecución **NO VERIFICADO**. Receta
para WSL2 abajo.

## Qué intercambia y cómo
En este diseño el **árbol se replica** en cada rango (cada uno lo construye
igual a partir del estado difundido), así que **no se comunica el árbol ni
pseudopartículas**. Lo que se comunica es:
- **Estado** (`px,py,pz,vx,vy,vz,mass`): `MPI_Bcast` desde el rango 0 al inicio.
- **Aceleraciones** (`ax,ay,az`): `MPI_Allgatherv` al final de cada paso, para
  que todos los rangos integren con el vector completo.

## Por qué no puede haber deadlock
- Sólo se usan **operaciones colectivas** (`Bcast`, `Allgatherv`), que **todos**
  los rangos llaman en el **mismo orden** y con las **mismas firmas**.
- No hay `Send`/`Recv` punto a punto, ni esperas circulares, ni locks.
- `Allgatherv` es una barrera colectiva: por construcción no hay espera mutua.

## Cómo se verifica (WSL2/Linux)
```bash
sudo apt-get install -y mpich && make
mpiexec -n 2 ./bh_mpi --n 4000 --mode 1 --theta 0
mpiexec -n 8 ./bh_mpi --n 4000 --mode 1 --theta 0
```
Con `theta=0`, el resultado (error vs oráculo) debe ser **el mismo** con 2 y con
8 ranks: confirma que el intercambio no altera el cálculo.

## Resultado esperado (NO medido)
- `error_rel_fuerza ~ 1e-15` para 2 y 8 ranks (idéntico → reparto correcto).
- Sin mensajes de bloqueo ni timeouts.

> **NO VERIFICADO**: no ejecutado por falta de MPI. Si en WSL `mpiexec -n 8`
> colgara, la causa NO sería el código (sólo colectivas), sino configuración de
> MPI/SSH local.
