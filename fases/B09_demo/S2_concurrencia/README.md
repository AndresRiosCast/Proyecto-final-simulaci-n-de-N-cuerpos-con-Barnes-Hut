# B09-S2 — Guion de concurrencia

Python comparte buffers entre procesos; OpenMP reparte recorridos con schedule
dinámico/guided; pthreads usa pool y contador de tareas; MPI reparte cuerpos e
intercambia resúmenes; CUDA usa buffers host/device, hilos por cuerpo y orden
Morton. Cada trabajador escribe una salida disjunta; el árbol es solo lectura.
MPI sigue **NO VERIFICADO** sin runtime local.
