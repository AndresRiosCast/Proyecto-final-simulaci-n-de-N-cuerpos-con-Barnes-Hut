# Plan de acción - Simulación gravitacional de N cuerpos (Barnes-Hut)

## 1. Contexto y reglas obligatorias

- **Problema:** Simulación gravitacional de N cuerpos con Barnes-Hut (G = 1, suavizado epsilon, integrador leapfrog, 100 pasos para medir, N de 20k a 200k).
- **4 versiones paralelas:**
  1. Python (multiprocessing / memoria compartida)
  2. C con OpenMP
  3. C con pthreads
  4. MPI (local / WSL2)
  5. CUDA (Google Colab, sin nsys ni ncu)
- **Evaluación:** Sin internet ni IA. Demo en vivo (distribución desconocida + modificación de código en el momento) y sustentación oral. Debes entender y modificar cualquier parte en menos de 5 minutos.
- **Flujo de trabajo (10 bloques x 5 subfases = 50 subfases):**
  - Trabajar UNA subfase a la vez y detenerse tras el commit pidiendo confirmación.
  - En cada subfase (`fases/BXX_nombre/SY_nombre/`): `README.md`, `pruebas.sh`, carpeta `capturas/` vacía (en `.gitignore`) e informe/evidencias locales en `informe_local/` (en `.gitignore`).
  - Commit local: `BXX-SY: descripcion` (correcciones: `BXX-SY: fix ...`). Sin push ni commits extra al cambiar de bloque.
- **Reglas técnicas:**
  - Validar primero contra oráculo O(N^2) (error relativo de fuerzas y conservación de energía) antes de paralelizar o medir rendimiento.
  - Estructuras planas: arreglos contiguos e índices enteros (sin punteros dinámicos).
  - Módulos separados: (a) particionado, (b) construcción del árbol, (c) criterio theta y recorrido, (d) integración.
  - Parámetros centralizados (theta, epsilon, dt, N, semilla, hilos/procesos/ranks/bloques).
  - Medición de tiempos por fase (`time.perf_counter`, `omp_get_wtime`, `MPI_Wtime`, `cudaEvent`) y sanitizers (`compute-sanitizer`, `valgrind`/ASan/UBSan, ThreadSanitizer).
  - Honestidad: nunca inventar mediciones ni resultados no ejecutados; marcar claramente lo corrido en local vs Colab.

## 2. Roadmap por bloques y subfases

### BLOQUE B01 - ORÁCULO O(N^2), BARNES-HUT SECUENCIAL Y BASE DE VALIDACIÓN
- **B01-S1:** Oráculo O(N^2), error relativo de fuerzas, energía total, paso leapfrog y umbrales base. (Completada)
- **B01-S2:** Octree plano secuencial, centro de masas, criterio theta, theta=0 vs theta>0 y posiciones coincidentes. (Completada)
- **B01-S3:** Integración leapfrog de 100 pasos con Barnes-Hut, conservación de energía y tiempos por fase. (Completada)
- **B01-S4:** Generadores de distribuciones (uniforme, cúmulo denso/Plummer, colisión/dos galaxias, concentración extrema). (Completada)
- **B01-S5:** Suite de validación numérica reproducible y línea base secuencial documentada. (Completada)

### BLOQUE B02 - ARQUITECTURA MODULAR Y PREPARACIÓN PARA PARALELISMO
- **B02-S1:** Separación estricta de módulos: particionado, construcción, recorrido e integración.
- **B02-S2:** Curvas de Morton (Z-order) y ordenamiento espacial para localidad de caché y particionado.
- **B02-S3:** Verificación de arreglos planos e índices enteros para memoria compartida, MPI y GPU.
- **B02-S4:** Pruebas de casos borde (cuerpos coincidentes, N pequeño/grande, dt y epsilon extremos, semillas fijas).
- **B02-S5:** Guía rápida de modificación en menos de 5 minutos para cambios durante la demo en vivo.

### BLOQUE B03 - VERSIÓN 1: PYTHON (MULTIPROCESSING / MEMORIA COMPARTIDA)
- **B03-S1:** Arreglos en memoria compartida para evitar copias costosas entre procesos.
- **B03-S2:** Particionado y balanceo dinámico de tareas para distribuciones desbalanceadas.
- **B03-S3:** Recorrido paralelo e integración leapfrog con medición de tiempos por fase.
- **B03-S4:** Validación vs oráculo y pruebas de escalabilidad para N de 20k a 200k.
- **B03-S5:** Análisis de overhead IPC/GIL, pruebas de estrés y cierre de B03.

### BLOQUE B04 - VERSIÓN 2: C CON OPENMP
- **B04-S1:** Esqueleto modular en C, flags de compilación y validación inicial con ASan/UBSan.
- **B04-S2:** Paralelización con OpenMP (recorrido e integración) y balanceo dinámico/guided.
- **B04-S3:** Estrategia para cúmulos densos y medición por fase con `omp_get_wtime()`.
- **B04-S4:** Auditoría de carreras con ThreadSanitizer (`-fsanitize=thread`) y validación numérica.
- **B04-S5:** Benchmarks reales en tu entorno (N de 20k a 200k), diagnóstico y cierre de B04.

### BLOQUE B05 - VERSIÓN 3: C CON PTHREADS
- **B05-S1:** Pool de hilos, sincronización sin deadlocks y particionado de trabajo.
- **B05-S2:** Balanceo dinámico para distribuciones desbalanceadas con pthreads.
- **B05-S3:** Integración leapfrog y medición de tiempos por fase.
- **B05-S4:** Auditoría con ThreadSanitizer y Valgrind (memoria y carreras).
- **B05-S5:** Comparativa OpenMP vs pthreads con datos medidos y cierre de B05.

### BLOQUE B06 - VERSIÓN 4: MPI (LOCAL / WSL2)
- **B06-S1:** Esqueleto MPI, reparto inicial de cuerpos y tiempos por fase con `MPI_Wtime()`.
- **B06-S2:** Intercambio de información del árbol / pseudopartículas entre ranks sin deadlocks.
- **B06-S3:** Balanceo de carga ante distribuciones concentradas o desbalanceadas.
- **B06-S4:** Validación de fuerzas y energía vs oráculo para distintos números de ranks.
- **B06-S5:** Pruebas de N de 20k a 200k en WSL2, análisis de comunicación vs cómputo y cierre de B06.

### BLOQUE B07 - VERSIÓN 5 (4A VERSIÓN PARALELA): CUDA (GOOGLE COLAB)
- **B07-S1:** Port a CUDA (`.cu`), gestión de memoria host/device y tiempos por fase con `cudaEvent`.
- **B07-S2:** Recorrido/construcción iterativa con arreglos planos y pila explícita (sin recursividad pesada).
- **B07-S3:** Reducción de divergencia de warps (ordenamiento Morton y organización de hilos).
- **B07-S4:** Ejecución de `compute-sanitizer` (memcheck / racecheck) en Colab y corrección de fallos.
- **B07-S5:** Validación numérica y pruebas de escalabilidad hasta 200k en Colab y cierre de B07.

### BLOQUE B08 - PRUEBAS CRUZADAS, DISTRIBUCIONES EXTREMAS Y ROBUSTEZ
- **B08-S1:** Validación cruzada entre las 4 versiones paralelas y el oráculo.
- **B08-S2:** Pruebas con distribuciones desconocidas/extremas (hiperdensas, outliers, asimétricas).
- **B08-S3:** Simulacro de modificaciones rápidas (< 5 min): cambiar theta, epsilon, N, métrica o fuerza.
- **B08-S4:** Pasada final de sanitizers / valgrind / compute-sanitizer tras ajustes.
- **B08-S5:** Consolidación de todas las mediciones reales obtenidas (local y Colab).

### BLOQUE B09 - PREPARACIÓN PARA DEMO EN VIVO Y SUSTENTACIÓN ORAL
- **B09-S1:** Guion de arquitectura (arreglos planos, theta, epsilon).
- **B09-S2:** Guion de concurrencia por versión (IPC, OpenMP, pthreads, MPI, CUDA).
- **B09-S3:** Guion de validación y rendimiento (oráculo, energía, tiempos por fase).
- **B09-S4:** Checklist de entorno (local, WSL2, Colab) y comandos de ejecución rápida.
- **B09-S5:** Simulacro de sustentación oral y preguntas difíciles.

### BLOQUE B10 - CIERRE, DOCUMENTACIÓN FINAL Y ENTREGA
- **B10-S1:** Revisión final de código (limpieza, parámetros centralizados, sin código muerto).
- **B10-S2:** Informe técnico final (metodología, resultados reales, limitaciones).
- **B10-S3:** Tabla comparativa final de rendimiento y validación por versión.
- **B10-S4:** Paquete reproducible (scripts, README de ejecución, notas de entorno).
- **B10-S5:** Revisión final de cumplimiento del enunciado y checklist de entrega.
