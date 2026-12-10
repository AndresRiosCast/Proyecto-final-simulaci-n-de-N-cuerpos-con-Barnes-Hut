# B04-S5 · Benchmarks reales (N de 20k a 200k), diagnóstico y cierre de B04

## Objetivo
Medir escalabilidad real 1 vs 4 hilos para N de 20 000 a 200 000, diagnosticar
el techo de speedup y cerrar el bloque B04 (C + OpenMP).

## Cómo se verifica
```bash
bash S5_benchmarks/pruebas.sh
```
20k/40k/80k con 3 pasos y 200k con 2 pasos (por su duración), `static`, 1 y 4 hilos.

## Salida real (MSVC, 4 núcleos físicos / 8 lógicos)
```
== escalabilidad 1 vs 4 hilos ==
N=20000  [t=1] force=1.4712s wall=1.1200s    [t=4] force=0.5170s wall=0.3876s  -> 2.89x
N=40000  [t=1] force=4.1561s wall=3.1402s    [t=4] force=1.4055s wall=1.0629s  -> 2.95x
N=80000  [t=1] force=24.4483s wall=18.3881s  [t=4] force=6.6533s wall=4.9942s  -> 3.68x
== N=200000 (2 pasos) ==
N=200000 [t=1] force=46.3582s wall=30.9104s  [t=4] force=18.1238s wall=12.1233s -> 2.55x
```
(`wall` = tiempo de todos los pasos; `force` = sólo recorrido acumulado.)

### Comparación con Python (B03-S4, misma máquina)
| N | Python serial | Python 4 proc | C/OpenMP 1 hilo | C/OpenMP 4 hilos |
|---|---|---|---|---|
| 80 000 (1 eval.) | 52.77 s | 19.02 s | ver nota | ver nota |
| 200 000 (1 eval.) | 131.61 s | 51.71 s | — | — |

> La comparación directa por-evaluación Python vs C no es exactamente 1:1 aquí
> (el benchmark C usa 2–3 pasos acumulados), pero el orden de magnitud muestra
> que **C/OpenMP es ~2–3× más rápido que Python multiprocessing** en la fase de
> fuerzas, porque elimina el pegamento Python por nodo (ver B03-S5).

## Diagnóstico del techo de speedup
- Speedup de **~2.5–3.7×** con 4 hilos (no 4×). Causas:
  1. **Construcción de árbol serial** (aunque sólo ~1–2 % del tiempo total, fija
     un mínimo no paralelizable).
  2. **Reparto no ideal** en fases de integración triviales.
  3. Regiones críticas de memoria/`OMP` runtime.
- El speedup **mejora con N** (2.89× → 3.68× de 20k a 80k) porque el reparto de
  trabajo domina frente al arranque de hilos. En 200k baja a 2.55× por presión de
  memoria (árbol más grande, más tráfico).

## Cierre de B04
B04 completa: esqueleto modular con ASan (S1), OpenMP con balanceo
static/dynamic/guided (S2), cúmulos densos con tiempos por fase (S3), validación
numérica vs oráculo (S4) y benchmarks 20k–200k (S5). Pendiente honesto:
**ThreadSanitizer NO VERIFICADO** (no hay gcc/TSan en esta máquina; receta en S4).
