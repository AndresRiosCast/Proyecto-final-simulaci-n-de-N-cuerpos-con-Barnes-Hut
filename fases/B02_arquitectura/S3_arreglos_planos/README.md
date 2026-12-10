# B02-S3 — Verificación de arreglos planos e índices enteros

El octree y el particionado deben ser **planos** (C-contiguos) y usar **índices
enteros** para poder enviarse sin conversión a memoria compartida (Python),
C/OpenMP, MPI y GPU. Esta subfase lo verifica estructuralmente.

## Qué se comprueba (`validar_arreglos.py`)

| Chequeo | Regla |
|---|---|
| Tipo | Todo `np.ndarray` con dtype `float64` o `int64` (sin listas) |
| Contigüidad | `array.flags["C_CONTIGUOUS"]` para todos |
| Dimensiones | `centers`/`centers_of_mass` `(M,3)`, `children` `(M,8)`, resto `(M,)` |
| Hijos | índices en `{-1} ∪ [0, M)` |
| Hojas | `leaf_particles` es partición exacta de `0..N-1` |
| Particionado | rangos y octantes en `int64` contiguo |

Se prueba con N ∈ {1, 7, 64, 500, 2000}.

## Por qué importa para cada versión

- **Memoria compartida:** `multiprocessing.shared_memory` exige buffers planos.
- **MPI:** sólo se envían arrays contiguos (`MPI_BYTE` sobre el buffer).
- **GPU:** `cudaMemcpy`/`cupy` requieren memoria contigua de dtype fijo.

## Ejecución

```bash
bash fases/B02_arquitectura/S3_arreglos_planos/pruebas.sh
```

## Resultado

`B02-S3 OK` — todos los arreglos son planos y de índices enteros.
