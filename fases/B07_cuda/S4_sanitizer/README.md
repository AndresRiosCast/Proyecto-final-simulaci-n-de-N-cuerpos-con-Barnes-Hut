# B07-S4 · Auditoría de memoria y carreras (compute-sanitizer / CUDASIM)

## Objetivo
Auditar memoria y carreras de la versión CUDA con `compute-sanitizer`
(memcheck / racecheck) y dejar registrados los casos borde.

## Qué se ejecuta
1. **`compute-sanitizer` — NO VERIFICADO en esta máquina.** Requiere el CUDA
   Toolkit, que **no está instalado** aquí (no hay `nvcc`/`compute-sanitizer`).
   Se deja el comando exacto para Colab con el `.cu` compilado.
2. **Casos borde en GPU real** (resultado finito, sin NaN/Inf).
3. **Sustituto local: CUDASIM.** El kernel se ejecuta bajo el **simulador de
   numba** (`NUMBA_ENABLE_CUDASIM=1`), que **comprueba límites** de los arreglos
   del device y de la pila local → detecta accesos fuera de rango que
   `compute-sanitizer` marcaría como `memcheck`.

## Cómo se verifica
```bash
bash S4_sanitizer/pruebas.sh
```

## Salida real
```
== compute-sanitizer ==
  NO VERIFICADO: compute-sanitizer no está instalado (requiere CUDA Toolkit).
  En Colab con el .cu compilado:
    compute-sanitizer --tool memcheck  ./bh_cuda --n 2000 --mode 1
    compute-sanitizer --tool racecheck ./bh_cuda --n 2000 --mode 1
== casos borde en GPU real (resultado finito, sin NaNs) ==
  N=1                nodos=  1  finito
  coincidentes(60)   nodos=  1  finito
  duplicados x100    nodos=  3  finito
== sustituto local: kernel bajo CUDASIM (comprobación de límites) ==
  (CUDASIM) simulación por CPU con comprobación de límites
  (CUDASIM) N=300 error_rel=1.298e-03
  (CUDASIM) N=1: OK nodos=1
  (CUDASIM) coincidentes: OK nodos=1
  (CUDASIM) dos_puntos_x100: OK nodos=3
  (CUDASIM) PASS: sin accesos fuera de rango ni divergencias ilegales
PASS: B07-S4 casos borde OK + CUDASIM sin accesos ilegales (compute-sanitizer NO VERIFICADO: requiere toolkit/Colab)
```

## Conclusión
- `compute-sanitizer` oficial **NO VERIFICADO** (sin toolkit); comando listo para
  Colab.
- Casos borde (N=1, cuerpos coincidentes, duplicados) dan resultados **finitos**
  sin NaN/Inf en la GPU real.
- El kernel bajo **CUDASIM** pasa la comprobación de límites → no hay accesos
  fuera de rango que `memcheck` reportaría.
