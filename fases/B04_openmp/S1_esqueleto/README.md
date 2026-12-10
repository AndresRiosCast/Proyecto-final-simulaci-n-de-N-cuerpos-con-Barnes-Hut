# B04-S1 · Esqueleto modular en C, flags de compilación y validación inicial

## Objetivo
Montar la base de la versión C del simulador con **módulos separados** (exigido
en README §1) y dejar probado que compila, corre y **reproduce el oráculo
O(N²)** cuando `theta = 0`.

## Qué se implementa
Código en `src/` (interfaz en `bh.h`), con la separación (a)-(d) del enunciado:

| Módulo | Archivo | Responsabilidad |
|---|---|---|
| (a) particionado | `particionado.c` | reparto por octante (counting sort) |
| (b) construcción | `arbol.c` | octree plano en arrays contiguos |
| (c) recorrido | `recorrido.c` | criterio theta + fuerzas + energía |
| (d) integración | `integracion.c` | leapfrog kick/drift con OpenMP |
| — utilidades | `util.c` | RNG xorshift, distribuciones, oráculo O(N²) |
| — driver | `main.c` | parámetros, tiempos por fase, modos run/validate |

Arreglos planos: `Node` en un array contiguo, hijos referenciados por índice
entero (`-1` = vacío), `leaf_particles[]` como lista de índices. Sin punteros
dinámicos dentro de la estructura.

### Flags de compilación
- gcc/MinGW (`Makefile`): `-O2 -std=c11 -fopenmp -Wall -Wextra`.
- MSVC (`build_msvc.bat`): `/O2 /openmp`.
- Sanitizers (gcc): `make build-asan` = `-fsanitize=address,undefined`;
  `make build-tsan` (S4). MSVC: `/fsanitize=address`.

> **Nota de entorno:** en esta máquina **no hay gcc**; se compiló con **MSVC
> Build Tools 2022** (`cl`), que soporta `/openmp`. La compilación con gcc queda
> como objetivo declarado en el Makefile (no ejecutada aquí).

## Cómo se verifica
```bash
bash S1_esqueleto/pruebas.sh     # gcc si existe, si no MSVC
```
El script compila y ejecuta dos comprobaciones.

## Salida real (MSVC, 4 hilos)
```
== S1: validacion numerica (theta=0 reproduce el oraculo O(N^2)) ==
validacion: N=800 theta=0.500 nodos=73
  error_rel_fuerza_theta   = 2.652e-04
  t_build=0.0000s t_bh=0.0022s t_direct=0.0044s
  error_rel_fuerza_theta0  = 9.983e-16   (theta=0 == directo)
  energia_init = -4.704678e-01
== S1: paso leapfrog y conservacion de energia (N=2000, 5 pasos) ==
energia: E0=-4.703704e-01 E1=-4.703704e-01 deriva_rel=4.328e-08
N=2000 threads=4 nodes=271 leaf=32 dist=0 steps=5
t_build=0.0009s t_force=0.0516s t_integ=0.0000s t_wall=0.0435s
fase: build=1.7% force=98.3% integ=0.0%
```

### AddressSanitizer (MSVC `/fsanitize=address`)
Compilado a `bh_omp_asan.exe` y ejecutado con la DLL `clang_rt.asan_dynamic`
en el `PATH`; **no reporta errores** de acceso (salida limpia). En gcc el
equivalente es `make build-asan` (ASan+UBSan); no ejecutado aquí por no haber gcc.

## Conclusión
- El esqueleto modular compila y **theta=0 reproduce el oráculo** (error ~1e-15).
- Con `theta=0.5` el error de fuerzas (~2.7e-4) es el aceptado por la
  aproximación multipolar; se afina en B04-S4.
- Conservación de energía: deriva ~4.3e-8 en 5 pasos con leapfrog.
- ASan (MSVC) sin hallazgos.
