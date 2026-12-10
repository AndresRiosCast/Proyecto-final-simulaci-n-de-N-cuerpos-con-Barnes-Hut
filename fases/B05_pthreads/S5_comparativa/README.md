# B05-S5 · Comparativa OpenMP vs pthreads y cierre de B05

## Objetivo
Comparar la versión **pthreads (B05)** con la **OpenMP (B04)** sobre la misma
máquina y cerrar el bloque B05.

## Cómo se verifica
```bash
bash S5_comparativa/pruebas.sh
```
Escalabilidad 1 vs 4 hilos (3 pasos) con `--schedule static`.

## Salida real — pthreads (MSVC/CreateThread, 3 pasos)
```
N=20000  [t=1] force=1.4048s wall=1.0557s   [t=4] force=0.4876s wall=0.3745s  -> 2.82x
N=40000  [t=1] force=3.9349s wall=2.8882s   [t=4] force=1.3341s wall=1.0168s  -> 2.84x
N=80000  [t=1] force=23.0518s wall=17.3472s [t=4] force=6.4628s wall=4.9208s  -> 3.53x
```

## Comparativa con OpenMP (B04, misma máquina)
| N | OpenMP t=4 wall | pthreads t=4 wall | Δ |
|---|---|---|---|
| 20 000 | 0.3876 s (2.89×) | 0.3745 s (2.82×) | ~ −3 % pthreads |
| 40 000 | 1.0629 s (2.95×) | 1.0168 s (2.84×) | ~ −4 % pthreads |
| 80 000 | 4.9942 s (3.68×) | 4.9208 s (3.53×) | ~ −1 % pthreads |

*(Δ compara tiempo absoluto de la fase de 3 pasos; el speedup depende del tiempo
serial medido en cada corrida, con variación de ±5 % entre ejecuciones.)*

## Análisis
- **Rendimiento casi idéntico** entre OpenMP y pthreads (diferencias dentro de
  la varianza de ejecución, ~1–4 %). El motor físico y el reparto de trabajo son
  los mismos; sólo cambia quién gestiona los hilos.
- **OpenMP es más simple de escribir** (una línea `#pragma omp`) y ofrece
  `schedule(runtime)` gratis. **pthreads** da control explícito del reparto
  (útil para enseñar el balanceo a mano y para integrar con código existente).
- Ambas alcanzan **~2.8–3.7×** con 4 hilos; el techo lo pone la **construcción de
  árbol serial** y la presión de memoria, no el mecanismo de hilos.
- En esta máquina pthreads se ejecutó vía `CreateThread`; en Linux con
  `gcc -pthread` el código compila tal cual (pthread real) — **NO VERIFICADO** en
  Linux por falta de gcc aquí.

## Cierre de B05
B05 completa: pool de hilos y particionado sin deadlocks (S1), balanceo
dinámico (S2), leapfrog con tiempos por fase (S3), auditoría TSan/Valgrind
declarada **NO VERIFICADO** + validación numérica (S4) y comparativa con OpenMP
(S5). Conclusión: **pthreads ≈ OpenMP en rendimiento**, a costa de más código.
