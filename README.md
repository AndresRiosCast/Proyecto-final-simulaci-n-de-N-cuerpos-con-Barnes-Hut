# Simulación gravitacional de N cuerpos con Barnes-Hut

Implementación y validación de una simulación gravitacional de N cuerpos. El proyecto usa el algoritmo Barnes-Hut para aproximar las fuerzas gravitacionales, suavizado numérico y un integrador leapfrog.

## Características

- Oráculo secuencial O(N²) para validar fuerzas y energía.
- Árbol espacial Barnes-Hut con arreglos planos e índices enteros.
- Integración leapfrog y cálculo de energía total.
- Generadores de distribuciones de cuerpos y casos de borde.
- Implementaciones de concurrencia con Python, OpenMP, pthreads, MPI y CUDA.
- Scripts de prueba por componente y validaciones numéricas reproducibles.

## Estructura

| Directorio | Contenido |
| --- | --- |
| `fases/B01_oraculo` | Referencia O(N²), Barnes-Hut secuencial e integración. |
| `fases/B02_arquitectura` | Módulos comunes, Morton y validaciones estructurales. |
| `fases/B03_python` | Implementación Python con memoria compartida. |
| `fases/B04_openmp` | Implementación en C con OpenMP. |
| `fases/B05_pthreads` | Implementación en C con pthreads. |
| `fases/B06_mpi` | Implementación distribuida con MPI. |
| `fases/B07_cuda` | Implementación y compatibilidad CUDA. |
| `fases/B08_robustez` | Validación cruzada, casos extremos y sanitizers. |
| `visualizacion` | Visualización de resultados. |

## Ejecución

Cada componente incluye su propio `README.md` y, cuando corresponde, un script `pruebas.sh`. Ejecute los comandos desde el directorio de la fase elegida.

Como punto de partida, la referencia secuencial se encuentra en:

```text
fases/B01_oraculo/S1_referencia/
```

## Validación

Las implementaciones se contrastan con la referencia O(N²) mediante error relativo de fuerzas y conservación de energía. Los resultados de rendimiento deben obtenerse al ejecutar las pruebas en el entorno objetivo; el repositorio no presenta mediciones no reproducibles como resultados definitivos.

## Requisitos por implementación

- Python 3 para las fases escritas en Python.
- Compilador C compatible con OpenMP o pthreads para las implementaciones correspondientes.
- Una instalación MPI para la fase MPI.
- CUDA o un entorno compatible para la fase CUDA.

Consulte el README de cada fase para los requisitos y comandos específicos.
