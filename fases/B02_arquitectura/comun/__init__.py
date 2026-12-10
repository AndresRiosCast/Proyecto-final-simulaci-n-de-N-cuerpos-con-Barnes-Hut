"""Paquete común de la simulación de N cuerpos Barnes-Hut.

Módulos separados por responsabilidad:
- parametros   : parámetros centralizados y validación.
- particionado : reparto de trabajo e índices enteros contiguos.
- arbol        : construcción del octree plano.
- recorrido    : criterio theta y cálculo de aceleraciones.
- integracion  : integrador leapfrog (kick-drift-kick).
- morton       : curvas Z-order para localidad espacial.
"""

from . import parametros, particionado, arbol, recorrido, integracion, morton

__all__ = ["parametros", "particionado", "arbol", "recorrido", "integracion", "morton"]
