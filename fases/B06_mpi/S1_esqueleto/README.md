# B06-S1 · Esqueleto MPI, reparto inicial de cuerpos y MPI_Wtime()

## Estado: NO VERIFICADO (sin MPI en esta máquina)
Esta máquina (**Windows**) **no tiene `mpicc`/`mpiexec`** instalados (se comprobó
`Get-Command mpicc, mpiexec, mpirun` → no encontrados). Por tanto **la
compilación y la ejecución quedan NO VERIFICADO**. El código y los scripts están
listos para ejecutarse en **WSL2/Linux** con MPICH/OpenMPI.

## Diseño MPI (reparto por objetivos, árbol replicado)
Archivo `src/bh_mpi.c`, reutilizando el núcleo común (`util`, `particionado`,
`arbol`, `recorrido` con `compute_forces_range`, `integracion`):

1. **Rango 0** genera el estado completo y lo difunde con `MPI_Bcast`.
2. **Todos los rangos** construyen el **mismo** octree localmente (redundante,
   pero evita comunicar la estructura y mantiene el código simple y correcto).
3. Cada rango calcula fuerzas **sólo para su rebanada** `[lo,hi)`
   (`compute_forces_range`) → cómputo distribuido.
4. `MPI_Allgatherv` reúne las aceleraciones; todos tienen el vector completo.
5. Cada rango integra el estado completo (leapfrog) → idéntico en todos.

Reparto inicial por **número de cuerpos**:
```
counts[r] = n/size (+1 si r < n%size),  disp[r] = prefijo
lo = disp[rank], hi = lo + counts[rank]
```
Tiempos por fase con **`MPI_Wtime()`**: `t_build`, `t_force`, `t_comm`, `t_integ`.

## Cómo se verifica (en WSL2/Linux)
```bash
sudo apt-get install -y mpich
make
mpiexec -n 4 ./bh_mpi --n 2000 --mode 1 --theta 0.5     # validación
mpiexec -n 4 ./bh_mpi --n 20000 --steps 3 --theta 0.5   # tiempos por fase
```
El script `S1_esqueleto/pruebas.sh` hace esto y, si no hay MPI, imprime
**NO VERIFICADO** con las instrucciones.

## Resultado esperado (NO medido aquí)
- `--mode 1` con `theta=0`: `error_rel_fuerza ~ 1e-15` (reproduce el oráculo).
- Fases: `t_force` domina; `t_comm` (Allgatherv) es pequeño frente a `t_force`
  para N grande, porque sólo se comunican 3 vectores de N doubles por paso.

> Se marca **NO VERIFICADO** para no inventar cifras: no se ejecutó en esta
> máquina por ausencia de MPI.
