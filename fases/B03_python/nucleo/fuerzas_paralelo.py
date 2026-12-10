"""Cálculo de aceleraciones Barnes-Hut repartido entre procesos (B03).

El árbol se construye una vez en el proceso principal y se publica, junto con el
buffer de aceleraciones, en **un único bloque de memoria compartida**. Los
workers reciben un rango de cuerpos objetivo (``targets``), recorren el árbol
compartido con la rutina vectorizada y escriben el resultado en el buffer
compartido, en posiciones disjuntas (sin carreras).

Políticas de reparto:

- ``estatica``: un bloque contiguo por proceso (``ceil(N/P)`` por worker).
- ``dinamica``: muchos trozos pequeños que el ``Pool`` reparte a quien quede
  libre (robo de trabajo a nivel de trozo); útil con distribuciones
  desbalanceadas.

El árbol y el buffer viven en el mismo bloque, así cada tarea abre un solo
``SharedMemory`` (menos overhead de IPC que publicar cada arreglo por separado).
"""

import multiprocessing as mp
import time

import numpy as np

from . import memoria_compartida as mc
from .vectorizado import aceleraciones_vectorizado


def _tarea(args):
    """Función de worker: calcula fuerzas de un subconjunto de cuerpos."""
    paquete_desc, targets, theta, epsilon = args
    vistas, shm = mc.adjuntar_paquete(paquete_desc)
    try:
        tree = mc.vista_arbol(vistas)
        cuenta = int(len(targets))
        if cuenta:
            parcial = aceleraciones_vectorizado(tree, theta, epsilon, targets=targets)
            vistas["acc"][np.asarray(targets)] = parcial
        return cuenta
    finally:
        mc.cerrar(shm)


def _trozos(total, trozos):
    """Divide ``range(total)`` en ``trozos`` bloques casi iguales."""
    bordes = np.linspace(0, total, trozos + 1).astype(np.int64)
    return [np.arange(bordes[k], bordes[k + 1], dtype=np.int64) for k in range(trozos)]


class MotorParalelo:
    """Pool de procesos persistente para calcular fuerzas por pasos."""

    def __init__(self, procesos=None):
        self.procesos = procesos or mp.cpu_count()
        self.pool = mp.Pool(processes=self.procesos)

    def aceleraciones(self, tree, theta, epsilon, particion="estatica", grano=None,
                      tiempos=None):
        """Devuelve las aceleraciones de todos los cuerpos del árbol."""
        n = len(tree.positions)
        campos = mc.empaquetar_arbol(tree)
        campos["acc"] = np.zeros((n, 3), dtype=np.float64)
        paquete_desc, shm = mc.publicar_paquete(campos)
        try:
            if particion == "dinamica":
                trozos = grano or self.procesos * 8
                idx = [t for t in _trozos(n, min(trozos, n)) if len(t)]
            else:  # estatica
                idx = [t for t in _trozos(n, min(self.procesos, n)) if len(t)]
            tareas = [(paquete_desc, t, theta, epsilon) for t in idx]
            t0 = time.perf_counter()
            self.pool.map(_tarea, tareas)
            if tiempos is not None:
                tiempos["force_seconds"] = tiempos.get("force_seconds", 0.0) + (
                    time.perf_counter() - t0
                )
            vistas, shm_lectura = mc.adjuntar_paquete(paquete_desc)
            resultado = np.array(vistas["acc"])
            mc.cerrar(shm_lectura)
            return resultado
        finally:
            mc.liberar(shm)

    def cerrar(self):
        self.pool.close()
        self.pool.join()


def aceleraciones_paralelas(tree, theta, epsilon, procesos=None, particion="estatica",
                            grano=None):
    """Atajo de una sola llamada (crea y destruye el pool)."""
    motor = MotorParalelo(procesos)
    try:
        return motor.aceleraciones(tree, theta, epsilon, particion=particion, grano=grano)
    finally:
        motor.cerrar()


def _autochequeo():
    import sys
    from pathlib import Path

    fases = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(fases / "B02_arquitectura"))
    from comun import arbol  # noqa: E402

    rng = np.random.default_rng(7)
    pos = rng.uniform(-1, 1, (40, 3))
    mas = np.full(40, 1.0 / 40)
    tree = arbol.construir(pos, mas)
    a_par = aceleraciones_paralelas(tree, 0.5, 0.02, procesos=2)
    a_ser = aceleraciones_vectorizado(tree, 0.5, 0.02)
    err = np.linalg.norm(a_par - a_ser) / np.linalg.norm(a_ser)
    assert err < 1e-12, err
    return f"fuerzas_paralelo OK (err={err:.2e})"


if __name__ == "__main__":
    print(_autochequeo())
