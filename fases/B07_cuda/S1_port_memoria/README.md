# B07-S1 · Port a CUDA, memoria host/device y tiempos con cudaEvent

## Objetivo
Portar el núcleo Barnes-Hut a la GPU y comprobar que (a) la GPU ve el
dispositivo, (b) el cálculo de fuerzas en la GPU **reproduce el oráculo O(N²)**
cuando `theta = 0`, y (c) los tiempos del kernel se miden con eventos CUDA.

## Qué se implementa
- `../src/nucleo_gpu.py`: núcleo en **numba.cuda** ejecutado sobre la GPU real
  de esta máquina (**GTX 1050 Ti, compute capability 6.1**).
- `../src/cuda_compat.py`: detección del dispositivo y ensamblado de `CUDA_HOME`.
- `../cuda/bh_cuda.cu`: port de referencia en CUDA C para Google Colab
  (**NO VERIFICADO** aquí: no hay `nvcc`/toolkit).

### Diseño (idéntico entre `.py` y `.cu`)
- Octree **plano** construido en CPU (arreglos contiguos, hijos por índice, sin
  punteros) → se copian a memoria de dispositivo: centros, semianchos, COM,
  masas, `children[8]` y hojas (`leaf_offsets`, `leaf_counts`, `leaf_particles`).
- Un **hilo por cuerpo objetivo** (=128 hilos/bloque); pila explícita local de
  `STACK_SIZE = 384` ints (ver S2). Criterio theta y suavizado Plummer idénticos
  a `recorrido.c` (B04/B05).

## Cómo se verifica
```bash
bash S1_port_memoria/pruebas.sh
```

## Salida real (GTX 1050 Ti, CC 6.1)
```
== estado de CUDA ==
GPU: NVIDIA GeForce GTX 1050 Ti  compute capability 6.1
hilos/bloque: 128  pila local: 384 int32/hilo
== validación numérica GPU vs oráculo O(N^2) ==
  theta=0.0  nodos=  640  error_rel=1.688e-15
  theta=0.5  nodos=  640  error_rel=2.074e-03
  theta=0.8  nodos=  640  error_rel=9.536e-03
== memoria host/device del árbol (N=2000) ==
  nodos=640  hojas_hijos=2000  arreglos_device~72.8 KiB
  estado (pos+vel+mass+acc)~187.5 KiB
== tiempos del kernel con cudaEvent (theta=0.5) ==
  N=20000 nodos=6054  kernel_ms = 138.47, 125.93, 115.07  (mediana 125.93 ms)
PASS: B07-S1 port CUDA, memoria host/device y tiempos con cudaEvent
```

## Conclusión
- `theta = 0` en la GPU da `1.688e-15`: **el recorrido de la GPU visita todos
  los cuerpos y coincide con el oráculo** (error de redondeo doble).
- La memoria del árbol para N=2000 ocupa ~73 KiB de arreglos de dispositivo más
  ~188 KiB de estado, holgado para la tarjeta de 4 GB (N=200k se probó en S5).
- Los tiempos usan `cudaEvent` (no `time.perf_counter`) → miden el kernel real.
