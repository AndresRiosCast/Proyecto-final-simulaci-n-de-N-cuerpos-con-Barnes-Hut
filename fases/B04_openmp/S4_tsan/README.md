# B04-S4 · Auditoría de carreras (ThreadSanitizer) y validación numérica

## Objetivo
Dos metas: (1) auditar carreras de datos con ThreadSanitizer; (2) validar
numéricamente el recorrido frente al oráculo O(N²) para varios `theta`.

## Estado de la auditoría TSan
- **`ThreadSanitizer`: NO VERIFICADO.** Esta máquina compila con **MSVC Build
  Tools 2022**, que **no incluye ThreadSanitizer** (sí AddressSanitizer).
  El `Makefile` deja `make build-tsan` (`-fsanitize=thread`) listo para gcc/clang;
  en Linux/WSL se ejecuta con:
  ```bash
  make build-tsan && ./bh_omp_tsan --n 1000 --mode 1 --theta 0.5 --threads 4
  ```
  Al no haber gcc aquí, no se pudo ejecutar. Se anota explícitamente.
- **Análisis estático de las regiones paralelas:** cada hilo escribe sólo en su
  índice `i` de `ax/ay/az` (o `vx/vy/vz`, `px/py/pz`); el árbol y las posiciones
  son **de sólo lectura** durante `compute_forces`. El único estado compartido
  escrito es el bloque por-cuerpo, disjunto por construcción → no hay carrera
  por diseño. (Esto es razonamiento, no sustituye a TSan; ver NO VERIFICADO.)

## Validación numérica (sí ejecutada)
`main.c --mode 1` calcula fuerzas por Barnes-Hut y por suma **directa O(N²)** y
mide el error relativo en norma L2:
```
error = ||a_BH - a_directo|| / ||a_directo||
```
Además comprueba que `theta = 0` (recorrido completo) **reproduce el oráculo**.

## Cómo se verifica
```bash
bash S4_tsan/pruebas.sh       # intenta TSan si hay gcc; siempre valida numérico
```

## Salida real (MSVC, N=1000, 4 hilos)
```
[TSan] NO VERIFICADO: MSVC no incluye ThreadSanitizer (ver README)
validacion: N=1000 theta=0.000 nodos=73
  error_rel_fuerza_theta  = 1.170e-15
  error_rel_fuerza_theta0 = 1.170e-15   (theta=0 == directo)
validacion: N=1000 theta=0.500 nodos=73
  error_rel_fuerza_theta  = 2.306e-04
  error_rel_fuerza_theta0 = 1.170e-15
validacion: N=1000 theta=0.800 nodos=73
  error_rel_fuerza_theta  = 4.421e-03
  error_rel_fuerza_theta0 = 1.170e-15
```

## Análisis
- `theta = 0` → error **~1e-15** (equivalente al oráculo en doble precisión):
  el recorrido está bien implementado.
- El error **crece con theta** como es de esperar (más aproximación): ~2.3e-4
  con 0.5 y ~4.4e-3 con 0.8. `theta = 0.5` es el valor de compromiso.
- **Pendiente honesto:** ejecutar `build-tsan` en WSL/gcc y adjuntar su salida;
  aquí queda **NO VERIFICADO** por falta de toolchain compatible.
