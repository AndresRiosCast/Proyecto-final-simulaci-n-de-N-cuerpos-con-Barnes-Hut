# B07-S3 · Reducción de divergencia de warps (orden Morton)

## Objetivo
Reducir la **divergencia de warps** y mejorar la localidad de caché ordenando los
cuerpos objetivo por **curva de Morton (Z-order)** antes de mapearlos a hilos, y
medir el efecto sobre el tiempo del kernel.

## Idea
Cada hilo procesa UN cuerpo y recorre el árbol. Si cuerpos vecinos en el espacio
caen en hilos vecinos del **mismo warp**, recorren ramas parecidas del octree:
menos divergencia y mejor caché (leen los mismos nodos). La permutación Morton
**no cambia la física**: al deshacerla, las aceleraciones coinciden con las del
orden original (`~3e-16`).

## Cómo se verifica
```bash
bash S3_morton_divergencia/pruebas.sh
```

## Salida real (N=80000, theta=0.5)
```
== divergencia de warps: orden original vs orden Morton (N=80000, theta=0.5) ==
  uniforme  naive=   688.9 ms  morton=   577.5 ms  speedup=1.19x  err(reorden)=3.57e-16
  plummer   naive=  1803.8 ms  morton=  1308.9 ms  speedup=1.38x  err(reorden)=2.82e-16
PASS: B07-S3 organización de hilos por Morton reduce divergencia/caché
```

## Conclusión
- Ordenar por Morton da **1.19× (uniforme)** y **1.38× (plummer)** de mejora en
  el kernel, con resultado idéntico (`err ~3e-16`, solo redondeo).
- El cúmulo denso (plummer) se beneficia más porque su localidad espacial es
  peor; Morton reordena para agrupar vecinos, reduciendo divergencia.
