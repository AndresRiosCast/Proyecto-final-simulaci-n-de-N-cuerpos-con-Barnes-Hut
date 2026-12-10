# B03-S3 · Recorrido paralelo e integración leapfrog con tiempos por fase

## Objetivo
Ejecutar la simulación completa (leapfrog kick-drift-kick) con las fuerzas
Barnes-Hut repartidas entre procesos y medir el tiempo **por fase**: construcción
del árbol (serial), cálculo de fuerzas (paralelo) e integración (aritmética).

## Qué se implementa
`nucleo/integracion_paralela.py` · `simular_paralelo(...)`:
- Idéntico esquema al integrador serial de B02, pero `fuerza_en` llama a
  `MotorParalelo.aceleraciones`.
- Tiempos acumulados: `tree_seconds`, `force_seconds`, `integration_seconds`,
  `wall_seconds`. La integración se obtiene como `wall − tree − force` para no
  contar dos veces las fuerzas.

## Cómo se verifica
```
python S3_recorrido_paralelo/validar_integracion.py
```
1. **1 vs 4 procesos** → resultados bit a bit idénticos (cada cuerpo lo resuelve
   una sola worker con la misma rutina vectorizada).
2. **vs oráculo O(N²)** (theta=0, N=200, 5 pasos) → error ~0.
3. **Tiempos por fase** (N=20000, 5 pasos, 4 procesos).

## Salida real (máquina local)

```
== 1) 1 proceso vs 4 procesos (misma semilla) ==
  error posiciones = 0.000e+00   error velocidades = 0.000e+00
== 2) vs oráculo O(N²) (theta=0, N=200, 5 pasos) ==
  error vs oráculo (theta=0) = 0.000e+00
== 3) tiempos por fase (N=20000, 5 pasos, 4 procesos) ==
  tree_build = 2.149s
  force      = 13.881s  (paralelo)
  integration= 0.035s
  wall       = 16.066s
  fraccion de pared en fuerzas = 86.4%
PASS: B03-S3 recorrido paralelo e integracion verificados
```

## Conclusión
El recorrido de fuerzas domina el 86% del tiempo de pared: es la fase que la
paralelización debe atacar. La integración es despreciable (0.035 s) y la
construcción del árbol sigue siendo serial (candidata a paralelizar en C/MPI).
El paralelismo no altera el resultado: 1 y 4 procesos dan posiciones idénticas.
