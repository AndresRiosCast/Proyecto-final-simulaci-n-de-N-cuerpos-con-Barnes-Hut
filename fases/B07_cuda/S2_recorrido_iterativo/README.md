# B07-S2 · Recorrido iterativo con arreglos planos y pila explícita

## Objetivo
Demostrar que el árbol es apto para GPU (arreglos planos, sin punteros) y que el
recorrido se hace **iterativamente con una pila explícita de tamaño fijo**, sin
recursión pesada, reproduciendo el oráculo cuando `theta = 0`.

## Qué se implementa
El árbol se materializa como un conjunto de arreglos contiguos con forma y dtype
conocidos (fácil de copiar a memoria de dispositivo). El recorrido de un cuerpo
objetivo es un **DFS con pila explícita**:

- `STACK_SIZE = 64 + MAX_DEPTH*8 = 64 + 40*8 = 384` ints por hilo.
- Cota: DFS con hasta 8 hijos por nodo y profundidad 40 → máximo **281** nodos
  pendientes; el margen es de **103 entradas**.

> Misma cota que `recorrido.c` (B04/B05): `64 + MAX_DEPTH*8`.

## Cómo se verifica
```bash
bash S2_recorrido_iterativo/pruebas.sh
```

## Salida real
```
== arreglos planos del árbol (una distribución de ejemplo) ==
  centers          shape=(1726, 3) dtype=float64
  half_widths      shape=(1726,) dtype=float64
  children         shape=(1726, 8) dtype=int64
  node_masses      shape=(1726,) dtype=float64
  centers_of_mass  shape=(1726, 3) dtype=float64
  leaf_offsets     shape=(1726,) dtype=int64
  leaf_counts      shape=(1726,) dtype=int64
  leaf_particles   shape=(4000,) dtype=int64
  -> sin punteros: los hijos son índices int; -1 = vacío
== cota de la pila explícita ==
  64 + MAX_DEPTH*8 = 64 + 40*8 = 384  (STACK_SIZE usado = 384)
  DFS con hasta 8 hijos por nodo y profundidad 40 -> 281 nodos pendientes máximo
  margen: 103 entradas
== theta=0: el recorrido iterativo = oráculo O(N^2) ==
  uniforme  nodos=  973  error_rel=2.019e-15
  plummer   nodos= 1336  error_rel=2.041e-15
PASS: B07-S2 recorrido iterativo (pila explícita) equivalente al oráculo
```

## Conclusión
- Todos los campos del árbol son arreglos de dtype fijo (`float64`/`int64`):
  **no hay punteros**, por lo que se copian a la GPU sin serializar estructuras.
- Con `theta = 0` el recorrido iterativo por la pila **equivale al oráculo**
  (`~2e-15`) en ambas distribuciones → la iteración no omite cuerpos.
- La pila de 384 entradas cubre la cota teórica (281) con margen de 103.
