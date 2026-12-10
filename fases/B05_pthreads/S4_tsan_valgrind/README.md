# B05-S4 · Auditoría con ThreadSanitizer y Valgrind

## Objetivo
Auditar la versión de hilos con **ThreadSanitizer** (carreras) y **Valgrind**
(fugas/memoria), y dejar validado numéricamente el resultado.

## Estado (honesto)
- **ThreadSanitizer y Valgrind: NO VERIFICADO.** Requieren gcc/clang + Linux.
  Esta máquina compila con **MSVC** (sin TSan ni valgrind). El `Makefile` deja
  listos `make build-tsan` (`-fsanitize=thread`) y la receta de valgrind:
  ```bash
  make build-tsan && TSAN_OPTIONS=halt_on_error=1 ./bh_threads_tsan \
       --n 1000 --mode 1 --threads 4 --schedule dynamic
  valgrind --error-exitcode=99 --leak-check=full ./bh_threads --n 300 --steps 1 --threads 2
  ```
  Se ejecutan en Linux/WSL; aquí no se pudo.

## Análisis estático de concurrencia (no sustituye a TSan)
- **Escrituras disjuntas**: cada hilo escribe sólo `ax/ay/az[lo..hi)` (o el bloque
  que toma del contador). No hay dos hilos escribiendo el mismo índice.
- **Único estado compartido escrito**: el contador `next` en modo dynamic, vía
  operación **atómica** (`InterlockedIncrement` / `__sync_fetch_and_add`).
- **Datos compartidos de lectura**: árbol (`Builder`), posiciones, masas, θ, ε —
  inmutables durante el reparto.
- **Sincronización**: `join` de todos los hilos antes de leer; sin locks
  anidados → sin deadlock.
- **Fugas**: los buffers (`works`, `ths`, `stack`) se liberan tras el join; el
  árbol se libera con `builder_free`.

## Validación numérica (sí ejecutada)
Equivalente parcial: el resultado con hilos se compara con el oráculo O(N²):
```
== validacion numerica equivalente ==
validacion: N=1000 threads=4 dyn=1 nodos=73
  error_rel_fuerza = 2.306e-04     (theta=0.5)
```
Coincide con B04/OpenMP y con la variante estática → el reparto dinámico no
corrompe resultados.

## Pendiente honesto
Ejecutar `build-tsan` y valgrind en WSL/gcc y adjuntar su salida; aquí queda
**NO VERIFICADO** por falta de toolchain compatible.
