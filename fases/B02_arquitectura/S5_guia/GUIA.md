# B02-S5 — Guía rápida de modificación (< 5 minutos)

Objetivo: durante la **demo en vivo** debes poder cambiar cualquier parámetro o
métrica en menos de 5 minutos y explicar el efecto. Esta guía da la receta
exacta y el archivo donde tocar.

## Mapa de responsabilidades

| Quiero cambiar… | Archivo | Línea/objeto |
|---|---|---|
| theta (criterio de apertura) | `comun/recorrido.py` | parámetro `theta` de `aceleraciones(...)` |
| epsilon (suavizado) | `comun/recorrido.py` | parámetro `epsilon` |
| N | `comun/parametros.py` | `Parametros(n=...)` |
| dt / pasos | `comun/integracion.py` | `simular(..., steps, dt)` |
| capacidad de hoja / profundidad | `comun/arbol.py` | `LEAF_CAPACITY`, `MAX_DEPTH` |
| distribución inicial | `comun/` (o B01-S4) | generador correspondiente |

## Receta 1 — cambiar theta en vivo (30 s)

```python
from comun import arbol, recorrido
tree = arbol.construir(pos, masa)
acc = recorrido.aceleraciones(tree, theta=0.7, epsilon=0.02)   # antes 0.5
```
Efecto esperado: theta mayor → menos nodos abiertos → más rápido pero más error
frente al oráculo O(N²). `theta=0` reproduce el oráculo.

## Receta 2 — cambiar epsilon (30 s)

```python
acc = recorrido.aceleraciones(tree, theta=0.5, epsilon=0.05)   # antes 0.02
```
Efecto: epsilon mayor → más suavizado → interacciones cercanas más débiles.

## Receta 3 — cambiar N (30 s)

```python
from comun.parametros import Parametros
p = Parametros(n=20000, steps=100)     # antes 64
```

## Receta 4 — añadir una métrica (2 min)

1. Añade la función en el módulo correspondiente (p. ej. momento total en
   `integracion.py`).
2. Llámala sobre `positions, velocities, masses` devueltos por `simular`.
3. Imprime el valor; no cambies la firma existente.

## Verificación de la demo

```bash
python fases/B02_arquitectura/S5_guia/demo_modificacion.py
```
Imprime una tabla `theta`, `epsilon`, `error_rel`, `tiempo_s` recorriendo varios
valores, demostrando que los cambios son inmediatos y medibles.

## Resultado

`DEMO OK` — cambio de parámetros en caliente, con efecto medido.
