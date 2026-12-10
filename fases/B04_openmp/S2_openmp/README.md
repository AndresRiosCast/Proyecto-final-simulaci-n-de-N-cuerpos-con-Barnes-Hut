# B04-S2 · Paralelización OpenMP y balanceo dinámico/guided

## Objetivo
Paralelizar el **recorrido** (fuerzas) y la **integración** con OpenMP, y poder
elegir la política de reparto (**static / dynamic / guided**) sin recompilar para
estudiar el balanceo de carga.

## Qué se implementa
- El bucle de cuerpos en `compute_forces` y los bucles de `leapfrog_kick`/
  `leapfrog_drift` usan `#pragma omp parallel for`.
- El **recorrido** usa `schedule(runtime)`: la política se toma de la variable de
  entorno **`OMP_SCHEDULE`** (`static`, `dynamic`, `guided`) en tiempo de
  ejecución. Así el mismo binario mide las tres sin recompilar.
- La **integración** (trivial, trabajo uniforme por cuerpo) usa `schedule(static)`.

Reparto de trabajo:
- `static`: bloque contiguo fijo por hilo → simple, pero sufre si el trabajo por
  cuerpo es desigual (cúmulos densos).
- `dynamic`: cada hilo toma el siguiente bloque de un contador compartido →
  balancea distribuciones desiguales a costa de algo de sincronización.
- `guided`: bloques grandes al principio y más pequeños al final → compromiso.

## Cómo se verifica
```bash
bash S2_openmp/pruebas.sh
```
Compara 1 vs 4 hilos (static) y dynamic/guided con 4 hilos, N=20000, 3 pasos.

## Salida real (MSVC, 4 núcleos físicos / 8 lógicos, N=20000, 3 pasos)
```
[static  t=1] force=1.4846s wall=1.1154s
[static  t=4] force=0.5302s wall=0.3981s   -> 2.80x
[dynamic t=4] force=0.4793s wall=0.3606s   -> 3.09x
[guided  t=4] force=0.5071s wall=0.3833s   -> 2.91x
```
(`wall` es el tiempo de los 3 pasos de dinámica; `force` acumula sólo el
recorrido. La fase de fuerzas domina: ~98–99 % del tiempo.)

## Análisis
- Con 4 hilos se logra **~2.8–3.1×** en la fase dominante (fuerzas); el límite
  práctico lo pone la construcción de árbol, que es **serial**.
- **dynamic** gana a **static** (~3.09× vs 2.80×) porque el coste por cuerpo no
  es uniforme (unas regiones del espacio están más pobladas).
- **guided** queda entre medias: buena opción si el desbalance es moderado.
- Para la demo: `OMP_SCHEDULE=dynamic` es la elección robusta; `static` es la
  más simple de explicar.
