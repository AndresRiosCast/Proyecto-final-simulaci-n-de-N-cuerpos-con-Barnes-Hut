# B08-S1 — Validación cruzada

Ejecuta las implementaciones sobre las mismas entradas reproducibles y compara
aceleraciones con el oráculo directo de B01. Python multiprocessing y CUDA
comparten posiciones, masas, `theta` y `epsilon`; las implementaciones C se
ejecutan en su modo de autovalidación porque su semilla se genera en C.

## Ejecución

En Windows: `python validar_cruzada.py`. En bash: `./pruebas.sh`.

## Evidencia local (2026-12-10)

La ejecución local con N=1500 produjo error theta=0 de 1.23e-15 a 1.42e-15
para Python/CUDA; con theta=0.5, Python y CUDA coincidieron entre sí a
1.05e-15 y su aproximación respecto al directo fue aproximadamente 2.15e-3.
OpenMP informó 9.98e-16 para theta=0 y pthreads 2.65e-4 con theta=0.5.

MPI no participa: no hay `mpicc`/`mpiexec` instalado. Sus resultados siguen
marcados **NO VERIFICADO**. La herramienta de este subpaso no sustituye el
oráculo para los binarios C: conserva su validación interna documentada.
