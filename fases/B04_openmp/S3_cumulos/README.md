# B04-S3 · Cúmulos densos y medición por fase con omp_get_wtime()

## Objetivo
Comprobar cómo una **distribución concentrada** (cúmulo denso) degrada el
recorrido frente a una uniforme, y desglosar el tiempo por fase (construcción,
fuerzas, integración) usando `omp_get_wtime()`.

## Qué se implementa
- `generar()` en `util.c` ofrece tres distribuciones:
  - `--dist 0`: uniforme en cubo `[-1,1]³`.
  - `--dist 1`: **cúmulo denso tipo Plummer** (más masa al centro, cola radial).
  - `--dist 2`: **dos galaxias** (dos discos separados con velocidad relativa).
- `main.c` instrumenta cada fase con `omp_get_wtime()` y reporta tiempos y
  porcentajes; `--csv` emite una línea parseable.
- El criterio theta exige abrir más celdas cuando hay mucha masa concentrada:
  menos aceptaciones de celda → más trabajo por cuerpo.

## Cómo se verifica
```bash
bash S3_cumulos/pruebas.sh
```
N=20000, 3 pasos, 4 hilos, para cada distribución.

## Salida real (MSVC, N=20000, 3 pasos, 4 hilos)
```
-- dist=0 (uniforme) --
N=20000 threads=4 nodes=4147 ...
t_build=0.0073s t_force=0.5102s t_wall=0.3877s
fase: build=1.4% force=98.6% integ=0.0%
-- dist=1 (Plummer) --
N=20000 threads=4 nodes=2441 ...
t_build=0.0113s t_force=1.8870s t_wall=1.4228s
fase: build=0.6% force=99.4% integ=0.0%
-- dist=2 (dos_galaxias) --
N=20000 threads=4 nodes=2583 ...
t_build=0.0093s t_force=0.5469s t_wall=0.4184s
fase: build=1.7% force=98.3% integ=0.0%
```

## Análisis
- El **cúmulo Plummer** es ~3.7× más lento que la uniforme (`force` 1.89 s vs
  0.51 s) **aunque tiene menos nodos** (2441 vs 4147). La razón: la masa
  concentrada obliga a descender más antes de aceptar una celda (menos
  aceptaciones theta), y las hojas del núcleo contienen muchos cuerpos que se
  suman cuerpo a cuerpo.
- Las **dos galaxias** se parecen a la uniforme en coste (0.55 s) porque cada
  disco es localmente uniforme.
- **La construcción del árbol es minoritaria** (0.6–1.7 %) en los tres casos;
  el recorrido domina. Por eso optimizar OpenMP en `compute_forces` es lo que
  más rinde.
- Conclusión de desempeño: la dificultad no es sólo `N` sino **cuánta masa cae
  en poco volumen** (cosa que B08-S2 estresará aún más).
