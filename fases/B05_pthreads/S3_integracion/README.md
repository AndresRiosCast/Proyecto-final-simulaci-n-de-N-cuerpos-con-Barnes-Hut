# B05-S3 · Integración leapfrog y medición de tiempos por fase

## Objetivo
Completar la simulación con **leapfrog** (kick–drift–kick) sobre las fuerzas
paralelas y medir el tiempo de cada fase (construcción / fuerzas / integración).

## Qué se implementa
- `integracion.c`: `leapfrog_kick` (medio paso de velocidad) y `leapfrog_drift`
  (paso completo de posición), en serie (la integración es O(N) trivial frente
  al recorrido; repartirla no aporta).
- Bucle por paso en `main_threads.c`:
  1. `kick` (½ dt) con aceleraciones actuales,
  2. `drift` (dt),
  3. reconstruir árbol,
  4. **fuerzas paralelas** (hilos),
  5. `kick` (½ dt).
- Tiempos por fase con `t_build`, `t_force`, `t_integ`, `t_wall`; energía para
  N pequeño.

## Cómo se verifica
```bash
bash S3_integracion/pruebas.sh
```

## Salida real (MSVC/CreateThread)
```
== S3: leapfrog con conservacion de energia (N=2000, 10 pasos, 4 hilos) ==
energia: E0=-4.703704e-01 E1=-4.703703e-01 deriva_rel=1.729e-07
N=2000 threads=4 nodes=287 sched=static dist=0 steps=10
t_build=0.0013s t_force=0.0891s t_integ=0.0000s t_wall=0.0819s
fase: build=1.4% force=98.6% integ=0.0%
== S3: tiempos por fase a mayor N (N=20000, 3 pasos) ==
N=20000 threads=4 nodes=4147 sched=dynamic dist=0 steps=3
t_build=0.0092s t_force=0.5203s t_integ=0.0000s t_wall=0.3960s
fase: build=1.7% force=98.3% integ=0.0%
```

## Análisis
- **Conservación de energía**: deriva relativa ~1.7e-7 en 10 pasos (leapfrog es
  simpléctico; la deriva es de truncamiento, no de disipación).
- **Fase dominante = fuerzas** (~98 %). Integración prácticamente 0 % (O(N)
  frente a O(N log N) del recorrido): por eso se paraleliza el recorrido.
- El desglose por fase coincide con B04 (OpenMP): el motor físico es el mismo;
  cambia sólo el mecanismo de paralelismo.
