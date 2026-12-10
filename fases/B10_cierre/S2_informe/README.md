# B10-S2 — Informe técnico final

Metodología: oráculo directo, Barnes-Hut plano, leapfrog y validación previa a
paralelizar. Resultados reales: B08-S1 produjo acuerdo theta=0 del orden
1e-15 para Python/CUDA y ~2e-3 con theta=.5; la GPU usada fue GTX 1050 Ti.
Limitaciones: MPI, Valgrind/TSan y compute-sanitizer no se ejecutaron en este
Windows y se mantienen explícitamente **NO VERIFICADO**.
