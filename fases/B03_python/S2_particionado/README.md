# B03-S2 · Particionado y balanceo dinámico de tareas

## Objetivo
Repartir el trabajo de fuerzas entre procesos de forma que ninguna worker quede
ociosa. Con distribuciones reales (galaxias, cúmulos) el coste Barnes-Hut por
cuerpo **no es uniforme**: los cuerpos del núcleo denso resuelven muchas más
interacciones que los del halo. Un reparto estático por bloques contiguos deja
un "straggler" que marca el tiempo de pared.

## Qué se implementa
`nucleo/fuerzas_paralelo.py` ofrece dos políticas en `MotorParalelo.aceleraciones`:
- `particion="estatica"`: un bloque contiguo por proceso (`ceil(N/P)`).
- `particion="dinamica"`: `procesos*8` trozos finos que el `multiprocessing.Pool`
  reparte **a quien quede libre** (robo de trabajo a nivel de trozo), con
  granularidad ajustable (`grano`).

## Cómo se verifica
`bash S2_particionado/pruebas.sh` o directamente:

```
python S2_particionado/validar_particion.py
```

Para que la comparación sea **determinista** (sin ruido de tiempos), se mide el
**número de interacciones** Barnes-Hut de cada trozo con un contador que replica
el recorrido. La distribución es un cúmulo denso + cascarón lejano + outliers,
**ordenada por radio** (análogo a Morton): bloques contiguos = regiones
coherentes de coste muy distinto.

Métrica de cola: cuánto corre el worker más lento respecto al ideal `total/P`.
- Estático: `peor_bloque / ideal`.
- Dinámico: `1 + peor_trozo_fino / ideal` (ideal + un trozo de cola).

## Salida real (máquina local)

```
distribucion desbalanceada: n=6000 nodos=777
== reparto ESTATICO (4 bloques contiguos) ==
  trabajo por bloque: [7404341, 6283981, 4905354, 1683984]
  ideal por worker = 5,069,415  peor bloque = 7,404,341
== reparto DINAMICO (32 trozos finos, reasignados por el Pool) ==
  trabajo por trozo: min=101,417 max=1,007,899 medio=633,677
  peor trozo = 1,007,899 (7.3x mas pequeño que el bloque estatico)
== efecto cola: cuanto corre el worker mas lento sobre lo ideal ==
  estatico : 1.46x el ideal (un bloque entero desbalanceado)
  dinamico : 1.20x el ideal (ideal + un trozo fino de cola)
PASS: B03-S2 particionado y balanceo dinamico verificados
```

## Conclusión
El trozo fino reduce el peor trozo de trabajo ~7× y el efecto cola de 1.46× a
1.20× del ideal: el `Pool` reasigna los trozos pequeños a los procesos que
terminan antes. En Barnes-Hut el coste por cuerpo es **bastante uniforme**, por
lo que el reparto estático ya es razonable y la ganancia del dinámico es de
segundo orden — un hallazgo honesto que se discute en S5.
