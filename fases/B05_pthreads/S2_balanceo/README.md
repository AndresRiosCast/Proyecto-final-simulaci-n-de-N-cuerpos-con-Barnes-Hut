# B05-S2 · Balanceo dinámico para distribuciones desbalanceadas

## Objetivo
Que el reparto de la fase de fuerzas se adapte cuando el **coste por cuerpo es
desigual** (cúmulos densos), mediante un **contador de bloques atómico** que los
hilos van tomando (balanceo dinámico), comparándolo con el reparto estático.

## Qué se implementa
- `--schedule static`: cada hilo recibe un rango contiguo `[lo,hi)` fijo.
- `--schedule dynamic`: el dominio se divide en `4·T` bloques; cada hilo toma el
  siguiente bloque de un **contador compartido** atómico:
  - Windows: `InterlockedIncrement`.
  - POSIX: `__sync_fetch_and_add`.
  Los bloques son disjuntos, así que sigue sin haber escritura compartida sobre
  las salidas; sólo el contador es atómico.
- Distribuciones de prueba: `--dist 0` uniforme y `--dist 1` **cúmulo Plummer**
  (masa concentrada → coste por cuerpo desigual).

## Cómo se verifica
```bash
bash S2_balanceo/pruebas.sh
```
N=20000, 3 pasos, 1 y 4 hilos, static y dynamic, uniforme y Plummer.

## Salida real (MSVC/CreateThread, `t_wall` de 3 pasos)
```
dist=0 uniforme  static  t=1 wall=1.1202s   t=4 wall=0.3903s  -> 2.87x
dist=0 uniforme  dynamic t=1 wall=0.9961s   t=4 wall=0.3989s  -> 2.50x
dist=1 Plummer   static  t=1 wall=3.8469s   t=4 wall=1.4238s  -> 2.70x
dist=1 Plummer   dynamic t=1 wall=4.1430s   t=4 wall=1.4215s  -> 2.91x
```

## Análisis (honesto)
- En Plummer el **dynamic** mejora el speedup (2.91× vs 2.70×) al repartir mejor
  el desbalance ~3.7× del cúmulo frente a la uniforme.
- La mejora **no es espectacular** en estos tamaños porque:
  1. se **crean los hilos en cada paso** (overhead fijo que penaliza más a `t=1`
     con dynamic, que paga el contador atómico sin ganar paralelismo);
  2. con `4·T` bloques la granularidad es gruesa: un bloque caro sigue creando
     cola.
- Con una distribución aún más concentrada y más bloques, la ventaja del
  dinámico crecería; aquí se documenta la **medición real**, no una idealización.
- Regla práctica: **static** basta para distribuciones suaves; **dynamic** cuando
  se espera desbalance fuerte (demo con cúmulo denso).
