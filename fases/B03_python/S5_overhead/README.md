# B03-S5 · Overhead de IPC/GIL, pruebas de estrés y cierre de B03

## Objetivo
Cuantificar por qué se usan **procesos y no hilos** (GIL), desglosar el costo de
IPC/memoria compartida dentro del camino paralelo, y estresar el pool para
descartar fugas de memoria compartida.

## Qué se implementa
`S5_overhead/validar_overhead.py` con tres experimentos:

1. **GIL**: tarea CPU-bound en Python puro (4 tareas × 20M iteraciones) con
   serial, 4 hilos (`ThreadPoolExecutor`) y 4 procesos (`mp.Pool`).
2. **Overhead por fase**: para N=20000 desglosa el tiempo paralelo en
   `publicar` (crear/copiar bloque) + `pool.map` (cómputo + apertura por tarea)
   + `leer`; y compara con una versión con **hilos** sobre el mismo árbol.
3. **Estrés**: 12 evaluaciones seguidas reutilizando el pool, verificando
   estabilidad del resultado (cada iteración crea y libera su bloque).

## Salida real (máquina local)

```
== 1) GIL: hilos vs procesos (tarea CPU-bound en Python puro) ==
  serial     = 8.735s
  4 hilos    = 7.908s  (speedup 1.10x -> GIL lo frena)
  4 procesos = 3.465s  (speedup 2.52x)
== 2) overhead por fase (N=20000, 4 procesos) ==
  serial          = 5.321s
  paralelo total  = 2.710s   (speedup 1.96x)
    - publicar    = 0.001s (0.0%)
    - pool.map    = 2.708s (99.9%)
    - leer        = 0.001s (0.0%)
  hilos(4)    = 3.983s (speedup 1.34x, err=0e+00) -> GIL limita
== 3) estrés: 12 evaluaciones seguidas con el mismo pool ==
  12 iteraciones OK, resultado estable
  tiempo por iteración: min=2.106s  medio=2.207s  max=2.758s
  (cada iteración crea y libera su bloque; no se acumulan fugas)
PASS: B03-S5 overhead, GIL y estrés verificados
```

## Análisis (cierre de B03)

- **GIL**: los hilos no escalan (1.10×) para CPU-bound en Python; los procesos sí
  (2.52×). Por eso B03 usa `multiprocessing`. Con numpy parte del bucle libera el
  GIL (la versión con hilos del recorrido logra 1.34×), pero el pegamento Python
  por nodo lo frena → proceso > hilo.
- **Overhead de IPC**: publicar y leer el bloque compartido cuesta **~0.0%** del
  tiempo paralelo; el 99.9% es el propio `pool.map`. La memoria compartida no es
  el cuello de botella; el límite real es el trabajo por-nodo replicado en cada
  worker y la construcción de árbol serial.
- **Techo de speedup**: ~2–2.9× con 4 núcleos (no 4×) por lo anterior. En N=200k
  el tiempo absoluto aun así baja de 131.6 s a 51.7 s.
- **Estabilidad**: 12 iteraciones seguidas con desviación mínima; cada iteración
  crea y libera su bloque, sin fugas.

## Cierre de B03
B03 queda completa: memoria compartida (S1), balanceo (S2), integración con
tiempos por fase (S3), validación y escalabilidad hasta 200k (S4) y análisis de
overhead/GIL con estrés (S5). Queda documentado que el techo de escalado de la
versión Python es de ~2.5–2.9× y la causa; las versiones en C/MPI/CUDA (B04–B07)
buscan superar ese techo.
