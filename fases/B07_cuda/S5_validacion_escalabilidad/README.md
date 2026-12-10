# B07-S5 · Validación numérica y escalabilidad GPU hasta 200k + cierre de B07

## Objetivo
Validar numéricamente la GPU real (theta=0 → oráculo; theta=0.5 → Barnes-Hut),
medir el kernel con `cudaEvent` para N de 20k a 200k y comparar contra la fase de
fuerzas de **B04 (C+OpenMP, 4 hilos, misma máquina)**.

## Cómo se verifica
```bash
bash S5_validacion_escalabilidad/pruebas.sh
```

## Salida real (GTX 1050 Ti, CC 6.1, theta=0.5, eps=0.02)
```
== validación numérica GPU vs oráculo ==
  uniforme  N=2000 theta=0.0: nodos= 640 error_rel=1.688e-15
  uniforme  N=2000 theta=0.5: nodos= 640 error_rel=2.074e-03
  plummer   N=2000 theta=0.0: nodos= 905 error_rel=1.672e-15
  plummer   N=2000 theta=0.5: nodos= 905 error_rel=2.353e-03
== escalabilidad del kernel (uniforme, cudaEvent, mediana de 3) ==
        N   nodos  GPU kernel ms  CPU 4T ref ms  speedup
    20000    6054         126.0          172.3    1.37x
    40000   21062         255.8          468.5    1.83x
    80000   34697         693.0         2217.8    3.20x
   200000   68876        1871.8         9061.9    4.84x
PASS: B07-S5 validación numérica y escalabilidad GPU 20k-200k medidas
```

`CPU 4T ref ms` son los tiempos de la **fase de fuerzas** de B04-S5 (C+OpenMP,
4 hilos, misma máquina); **speedup = CPU_4T / GPU** de esa misma fase.

## Conclusión
- **Validación:** theta=0 → `~1.7e-15` (oráculo); theta=0.5 → `~2e-3` (BH). La
  GPU implementa la misma matemática que las versiones C.
- **Escalabilidad:** N=200k entra y corre en la tarjeta de 4 GB (68876 nodos).
- **Rendimiento:** frente a la fase de fuerzas de C+OpenMP (4 hilos) el kernel
  GPU llega a **4.84×** a 200k; el speedup crece con N porque el coste por cuerpo
  domina sobre el overhead de lanzamiento.

## Cierre de B07
- B07 S1–S5 ejecutados en la **GPU real** vía `numba.cuda`.
- **NO VERIFICADO** (marcado honestamente): compilación del `.cu` con `nvcc` y
  `compute-sanitizer` en Colab — no hay CUDA Toolkit en esta máquina Windows; la
  receta para Colab está en `../colab/README_colab.md`.
