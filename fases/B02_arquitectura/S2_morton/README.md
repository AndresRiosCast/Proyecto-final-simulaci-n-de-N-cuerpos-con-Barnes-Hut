# B02-S2 — Curvas de Morton (Z-order) y ordenamiento espacial

`comun/morton.py` codifica cada posición en un entero de 64 bits intercalando
los bits de x, y, z (Z-order). Ordenar por ese código agrupa en memoria los
cuerpos espacialmente cercanos, lo que mejora la localidad de caché y permite
repartir bloques contiguos a procesos/hilos/ranks/GPU.

## Funciones

- `codigo_morton(positions, bits=21)` → `uint64` por cuerpo.
- `orden_morton(positions)` → permutación `int64`.
- `reordenar(positions, velocities, masses)` → estado reordenado + perm.

## Criterios de éxito (`validar_morton.py`)

1. Intercalado correcto: `(0,0,0)→0`, `(1,1,1)→63` con 2 bits.
2. El orden es una biyección (`int64`) de `0..N-1`.
3. Con N=2000 y 16 bloques, el volumen medio de bloque en orden Morton es
   al menos **1.5× menor** que en orden original (mejora de localidad).

## Ejecución

```bash
bash fases/B02_arquitectura/S2_morton/pruebas.sh
```

## Resultado

`B02-S2 OK` — mejora de localidad medida > 1.5× (ver salida).
