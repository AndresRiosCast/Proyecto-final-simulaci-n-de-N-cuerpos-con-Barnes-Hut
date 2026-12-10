# B07 · Ejecución en Google Colab (CUDA Toolkit completo)

En esta máquina Windows **no hay CUDA Toolkit** (`nvcc`/`compute-sanitizer`), así
que el archivo `../cuda/bh_cuda.cu` **no se compiló aquí** (NO VERIFICADO). La
ejecución real de esta máquina se hizo con **numba.cuda** sobre la GTX 1050 Ti
(`../src/nucleo_gpu.py`), que reproduce la misma matemática y sí se validó.

Para ejecutar la versión `.cu` en **Colab** (runtime GPU, p. ej. T4):

```python
# 1) Subir el archivo cuda/bh_cuda.cu al entorno de Colab
!nvcc -O3 -arch=sm_75 -o bh_cuda bh_cuda.cu
# 2) Validación contra el oráculo O(N^2): theta=0 -> ~1e-15
!./bh_cuda --n 2000 --mode 1 --theta 0.0
!./bh_cuda --n 2000 --mode 1 --theta 0.5
# 3) Tiempos por fase con cudaEvent
!./bh_cuda --n 20000 --steps 3 --theta 0.5
# 4) Sanitizers (memcheck / racecheck)
!compute-sanitizer --tool memcheck  ./bh_cuda --n 2000 --mode 1
!compute-sanitizer --tool racecheck ./bh_cuda --n 2000 --mode 1
```

Notas:
- `-arch=sm_75` para T4; usar `sm_80`(A100) u `sm_86`(RTX 30xx) si cambia la GPU.
- El `.cu` usa el **mismo diseño** que `nucleo_gpu.py`: octree plano en CPU,
  copia de arreglos a la GPU, un hilo por cuerpo con **pila explícita** de
  tamaño `64 + MAX_DEPTH*8 = 384` y criterio theta idéntico a `recorrido.c`.
- `compute-sanitizer` es la auditoría oficial de memoria/carreras; en esta
  máquina se sustituyó por el **simulador de numba** (CUDASIM) con comprobación
  de límites (ver `../S4_sanitizer/`).

## Ejecutar la versión numba en Colab (alternativa sin .cu)

```python
!pip -q install numba numpy
# subir la carpeta fases/B07_cuda y ejecutar:
!python S1_port_memoria/validar_port.py
```
En Colab con toolkit completo, `cuda_compat.ensure_cuda()` detecta la GPU del
sistema directamente (no necesita ensamblar CUDA_HOME desde pip).
