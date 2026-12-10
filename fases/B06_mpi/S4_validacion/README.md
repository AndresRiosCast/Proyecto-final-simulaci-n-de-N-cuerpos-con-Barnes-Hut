# B06-S4 · Validación de fuerzas y energía vs oráculo por número de ranks

## Estado: NO VERIFICADO (sin MPI en esta máquina)

## Qué se valida
`bh_mpi --mode 1` calcula las fuerzas por Barnes-Hut **repartidas entre ranks**,
las reúne con `Allgatherv`, y el **rango 0** las compara contra el oráculo
**directo O(N²)** (`direct_forces`), imprimiendo:
```
error_rel_fuerza = ||a_BH - a_directo|| / ||a_directo||
energia_init     = K + U (suavizada por epsilon)
```
Se ejecuta para **1, 2, 4 y 8 ranks** y se comprueba que:
- con **`theta = 0`** (recorrido completo) el error es **~1e-15** en todos; y
- con **`theta = 0.5`** el error es el controlado (~1e-4), igual con cualquier
  número de ranks.

Que el error **no dependa** del número de ranks prueba que el **reparto +
Allgatherv** no altera el resultado.

## Cómo se verifica (WSL2/Linux)
```bash
sudo apt-get install -y mpich && make
for R in 1 2 4 8; do mpiexec -n $R ./bh_mpi --n 2000 --mode 1 --theta 0; done
mpiexec -n 4 ./bh_mpi --n 2000 --mode 1 --theta 0.5
```

## Resultado esperado (NO medido)
| ranks | theta | error_rel_fuerza esperado |
|---|---|---|
| 1 | 0 | ~1e-15 |
| 2 | 0 | ~1e-15 |
| 4 | 0 | ~1e-15 |
| 8 | 0 | ~1e-15 |
| 4 | 0.5 | ~1e-4 |

Estos valores coinciden con los medidos en B04/B05 (mismo motor): `theta=0` da
~1.17e-15 y `theta=0.5` ~2.3e-4 para N=1000. Aquí **no se ejecutó en MPI**.

> **NO VERIFICADO**: cifras esperadas por continuidad con B04/B05; sin MPI local
> no se ejecutó el binario.
