# B05-S1 · Pool de hilos, sincronización sin deadlocks y particionado

## Objetivo
Implementar la versión con **hilos explícitos** del simulador (versión 3 del
enunciado: C con pthreads): repartir la fase de fuerzas entre hilos con un
particionado claro, sincronizar sin deadlocks y validar el resultado.

## Entorno (honestidad)
- El enunciado pide **pthreads**. Esta máquina es **Windows**, donde no hay
  pthreads nativo. Por eso `main_threads.c` abstrae el hilo tras una misma
  función `worker`:
  - **Linux/WSL/MinGW**: `pthread_create` / `pthread_join` (`gcc -pthread`).
  - **Windows/MSVC**: `CreateThread` / `WaitForSingleObject` (mismo algoritmo).
- Aquí se ejecutó la variante **Windows (`CreateThread`)**; la ruta `pthread`
  está lista para compilarse con `make` en Linux/WSL (no ejecutada por no haber
  gcc en esta máquina) → **NO VERIFICADO en Linux**.

## Qué se implementa
- `src/main_threads.c`: driver con hilos. Reparte las fuerzas en rangos
  **contiguos** `[lo, hi)`:
  ```
  lo = n * t / T ,  hi = n * (t+1) / T      (hilo t de T)
  ```
- Cada hilo escribe sólo en `ax/ay/az[lo..hi)` → **sin escritura compartida**,
  por lo que no hace falta candado y no puede haber interbloqueo.
- `Join` espera a que **todos** los hilos terminen antes de leer resultados
  (barrera por join). Al no haber locks anidados ni espera circular, no hay
  deadlock por diseño.
- El árbol y las posiciones son **de sólo lectura** durante el reparto.

## Cómo se verifica
```bash
bash S1_pool_hilos/pruebas.sh
```

## Salida real (MSVC/CreateThread, 4 hilos)
```
== S1: validacion numerica con hilos (BH vs oraculo O(N^2)) ==
validacion: N=1000 threads=4 dyn=0 nodos=73
  error_rel_fuerza = 2.306e-04
  t_build=0.0000s t_par=0.0031s
== S1: particionado contiguo [lo,hi) y join sin deadlock (N=2000, 4 hilos) ==
energia: E0=-4.703704e-01 E1=-4.703704e-01 deriva_rel=4.328e-08
N=2000 threads=4 nodes=271 sched=static dist=0 steps=5
t_build=0.0006s t_force=0.0472s t_integ=0.0000s t_wall=0.0402s
fase: build=1.3% force=98.7% integ=0.0%
```

## Conclusión
- El error `2.306e-04` con `theta=0.5` es **idéntico** al de B04 (OpenMP): el
  reparto entre hilos no altera el resultado (dominios disjuntos).
- `theta=0` reproduce el oráculo (~1e-15, ver S4).
- Conservación de energía ~4.3e-8 en 5 pasos; hilos termnan y hacen join sin
  bloqueos.
