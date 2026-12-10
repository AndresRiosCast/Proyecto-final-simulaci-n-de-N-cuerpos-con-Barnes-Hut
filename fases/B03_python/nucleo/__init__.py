"""Núcleo de B03: recorrido Barnes-Hut vectorizado y utilidades de paralelismo.

Módulos:
- ``vectorizado``: recorrido Barnes-Hut vectorizado por nodo (base numérica).
- ``memoria_compartida``: publica/adjunta el octree en bloques compartidos.
- ``fuerzas_paralelo``: reparte el cálculo de fuerzas entre procesos.
- ``integracion_paralela``: leapfrog con fuerzas paralelas y tiempos por fase.
- ``benchmark``: validación y barrido de rendimiento/escalabilidad.
"""
