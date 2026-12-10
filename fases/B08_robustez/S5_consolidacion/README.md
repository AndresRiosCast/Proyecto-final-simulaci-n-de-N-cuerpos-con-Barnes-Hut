# B08-S5 — Consolidación de evidencia

| Versión | Evidencia local | Limitación |
|---|---:|---|
| Python multiprocessing | Sí | IPC/GIL medidos en B03 |
| OpenMP y pthreads | Sí | TSan/Valgrind no disponible en Windows |
| MPI | No | sin MPI local; receta WSL2 en B06 |
| CUDA Numba | Sí, GTX 1050 Ti | compute-sanitizer/Colab no verificados |

Las mediciones se mantienen en los README de su subfase; no se inventan valores
para combinaciones no ejecutadas.
