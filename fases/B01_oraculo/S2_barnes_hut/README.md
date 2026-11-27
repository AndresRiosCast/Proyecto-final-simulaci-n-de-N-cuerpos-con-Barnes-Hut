# B01-S2: árbol Barnes–Hut secuencial

## Qué cambió y por qué

Se añadió un octree con nodos almacenados en arreglos NumPy contiguos. Cada nodo tiene hasta ocho índices de hijos; los nodos hoja refieren a un único arreglo plano de índices de cuerpos. El árbol calcula masa y centro de masa por nodo. El recorrido es iterativo y abre cualquier nodo que contenga el cuerpo consultado, para no incluir su propia masa en una aproximación agregada.

El criterio de apertura es `2 * half_width / distancia < theta`. `theta=0` abre todos los nodos y debe coincidir con el oráculo directo. Hojas con posiciones exactamente coincidentes se detienen antes de subdividir indefinidamente.

## Comandos de prueba

Requiere Python 3 y NumPy. Desde esta carpeta:

```sh
python ../S1_referencia/validar.py
python validar_barnes_hut.py
```

En Linux/WSL: `sh pruebas.sh`. En PowerShell, ejecutar los dos comandos `python` anteriores.

## Resultado esperado

El oráculo de B01-S1 pasa. La prueba Barnes–Hut usa 256 cuerpos con semilla fija y verifica error de fuerza ≤ 1e-14 en `theta=0`, error relativo ≤ 0.01 en `theta=0.7`, y un conjunto de 32 posiciones coincidentes sin subdivisión infinita ni valores no finitos. También imprime tiempos locales de construcción y recorrido; son datos diagnósticos del caso pequeño, no un benchmark de rendimiento.

Resultado de esta ejecución: 71 nodos; error relativo `6.295e-16` con `theta=0` y `4.683e-03` con `theta=0.7`. El cúmulo coincidente produjo aceleraciones finitas en una única hoja.

## Evidencia PNG

- `capturas/01_salida_barnes_hut.png`: salida real del validador, incluyendo umbrales, métricas y caso concentrado.
- `capturas/02_error_fuerza_vs_oraculo.png`: comparación de errores medidos con los límites de aceptación.

El primer PNG es un render fiel de la salida capturada por el proceso, no una captura del escritorio. Los tiempos varían entre ejecuciones y no deben citarse como resultados de rendimiento.

## Informe detallado de B01-S2

Esta subfase tiene su propio informe, separado del de B01-S1:

- Word editable: `informe_local/B01-S2_barnes_hut/B01-S2_arbol_barnes_hut.docx`
- PDF: `informe_local/B01-S2_barnes_hut/B01-S2_arbol_barnes_hut.pdf`

El informe explica la representación plana, la construcción y el recorrido, el criterio theta, las decisiones para posiciones coincidentes, los comandos ejecutados, los resultados medidos y las limitaciones. Incluye los dos PNG de `capturas/`. Los informes locales y las capturas están excluidos de Git por diseño.

## Qué estudiar

- Octantes, centro y semiancho de la caja del nodo.
- Masa y centro de masa agregados.
- Criterio de apertura y efecto de `theta` sobre precisión y trabajo.
- Por qué se abre todo nodo que contiene el cuerpo objetivo.
- Hojas con varios cuerpos y límite de profundidad ante concentraciones extremas.
- Diferencia entre arreglos planos del árbol y listas temporales usadas al construirlo.
