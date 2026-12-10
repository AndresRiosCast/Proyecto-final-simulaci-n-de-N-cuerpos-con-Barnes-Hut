# B03-S1 · Arreglos en memoria compartida para procesos Python

## Objetivo
Evitar que cada proceso `multiprocessing` copie el octree completo en cada paso.
El árbol se construye una sola vez en el proceso principal y se publica en un
bloque `multiprocessing.shared_memory`; los workers lo leen **sin copiarlo** y
escriben sus aceleraciones en un buffer compartido en rangos disjuntos.

## Qué se implementa
- `nucleo/memoria_compartida.py`:
  - `publicar` / `adjuntar`: publica `{nombre: ndarray}` y reconstruye vistas
    numpy sin copia; el descriptor que cruza la frontera de proceso solo lleva
    `(nombre, dtype, shape)`, es decir bytes, no los datos.
  - `publicar_paquete` / `adjuntar_paquete`: empaqueta **todo** el octree y el
    buffer de aceleraciones en **un único** bloque contiguo (menos aperturas de
    `SharedMemory` por tarea, clave para el particionado dinámico de S2).
  - `empaquetar_arbol` / `vista_arbol`: extraen los arreglos contiguos del
    `FlatOctree` y reconstruyen un objeto con la misma interfaz de lectura.
- `nucleo/fuerzas_paralelo.py`: `MotorParalelo` (pool de procesos persistente)
  que reparte los cuerpos objetivo entre workers.

## Cómo se verifica
`bash S1_memoria_compartida/pruebas.sh` o directamente:

```
python S1_memoria_compartida/validar_memoria.py
```

Comprueba cuatro cosas:
1. **Ida y vuelta sin pérdida**: lo publicado y re-adjuntado coincide bit a bit.
2. **Memoria realmente compartida**: un cambio escrito por una vista se ve al
   volver a adjuntar el bloque (una copia NO propagaría el cambio).
3. **Coste de la frontera de proceso**: el descriptor serializado es una
   fracción ínfima del tamaño de los datos → la copia por paso se evita.
4. **Equivalencia numérica**: las fuerzas paralelas coinciden **exactamente**
   (error 0) con el recorrido vectorizado secuencial sobre el mismo árbol.

## Salida real (máquina local, Python 3.13.7, numpy 2.5.3)

```
== 1) ida y vuelta en memoria compartida ==
  OK: 2 arreglos reconstruidos sin pérdida
== 2) memoria realmente compartida (no copia) ==
  cambio visible tras re-adjuntar: True
  OK: el mismo buffer se comparte entre procesos (zero-copy)
== 3) coste de la frontera de proceso (descriptor) ==
  datos del octree =  1,682,000 bytes
  descriptor pickle=        545 bytes  (0.03% del total)
  copia evitada    =  1,681,455 bytes por paso
== 4) equivalencia paralelo vs secuencial ==
  error_rel = 0.000e+00
PASS: B03-S1 memoria compartida y zero-copy verificados
```

## Conclusión
Con memoria compartida, lo único que cruza la frontera de proceso por paso es el
descriptor (~545 B) y los índices de los cuerpos objetivo; el octree de ~1.6 MB
no se copia. La equivalencia numérica es exacta (error 0.0).
