# B03-S4 · Validación vs oráculo y escalabilidad (N de 20k a 200k)

## Objetivo
Comprobar que la versión Python multiprocessing es **numéricamente correcta**
frente al oráculo O(N²) y medir cómo escala el tiempo de una evaluación de
fuerzas al crecer N desde 20 000 hasta 200 000.

## Qué se implementa
`S4_escalabilidad/validar_escalabilidad.py`:
- **Validación**: fuerzas paralelas vs `nbody_reference.accelerations` (oráculo
  O(N²)) con `theta=0` (recorrido exacto) para N de 200 a 1000.
- **Escalabilidad**: para cada N mide `build` (árbol, serial), fuerza serial
  (vectorizada) y fuerza con 4 procesos; reporta speedup y error.

`benchmark.py` (núcleo) reúne las mismas rutinas para reutilizarlas.

## Cómo se verifica
```
python S4_escalabilidad/validar_escalabilidad.py       # 20k–80k
```
El barrido de N=200k se ejecutó aparte (una sola evaluación de fuerzas) por su
duración; cifras abajo.

## Salida real (máquina local, 4 núcleos físicos / 8 lógicos)

Validación vs oráculo:

```
n=  200  error_rel_fuerza = 3.773e-16
n=  500  error_rel_fuerza = 7.098e-16
n= 1000  error_rel_fuerza = 9.154e-16
```

Escalabilidad (una evaluación de fuerzas, theta=0.5, leaf_capacity=32):

```
      N   nodos  build(s)  serial(s) paralelo(s)  speedup      err
  20000    3959      0.40       7.15        4.11    1.74x    0e+00
  40000    4680      0.39      16.92        5.87    2.88x    0e+00
  80000    4815      0.47      52.77       19.02    2.77x    0e+00
```

N=200000 (ejecución aparte):

```
N=200000 nodos=37152 build=3.01s serial=131.61s paralelo4=51.71s speedup=2.55x err=0
```

## Conclusión
- **Corrección**: error ~1e-15 frente al oráculo en todo el rango validado.
- **Escalabilidad**: el speedup con 4 procesos se estabiliza en ~2.5–2.9× (no 4×)
  por el overhead por-nodo replicado en cada worker y la construcción de árbol
  serial; aun así el tiempo absoluto baja de 131.6 s a 51.7 s en N=200k.
- Los errores de fuerza son 0 respecto a la versión serial vectorizada (misma
  rutina, mismos datos): el reparto no cambia el resultado.
