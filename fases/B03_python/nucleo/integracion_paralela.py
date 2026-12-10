"""Integrador leapfrog kick-drift-kick con fuerzas Barnes-Hut paralelas (B03).

Igual que ``comun.integracion`` pero sustituye el recorrido secuencial por
``MotorParalelo.aceleraciones``. Registra tiempos por fase:
construcción de árbol (serial), cálculo de fuerzas (paralelo) e integración.
"""

from time import perf_counter

import numpy as np

from . import memoria_compartida  # noqa: F401  (asegura el paquete)
from .fuerzas_paralelo import MotorParalelo


def _importar_arbol():
    import sys
    from pathlib import Path

    fases = Path(__file__).resolve().parents[2]
    ruta = str(fases / "B02_arquitectura")
    if ruta not in sys.path:
        sys.path.insert(0, ruta)
    from comun import arbol as _arbol

    return _arbol


def simular_paralelo(positions, velocities, masses, steps, dt, epsilon, theta,
                     motor, particion="estatica", grano=None,
                     leaf_capacity=8, max_depth=40):
    """Ejecuta leapfrog con fuerzas paralelas y devuelve (pos, vel, tiempos)."""
    arbol = _importar_arbol()
    positions = np.asarray(positions, dtype=np.float64).copy()
    velocities = np.asarray(velocities, dtype=np.float64).copy()
    masses = np.asarray(masses, dtype=np.float64)
    if positions.ndim != 2 or positions.shape[1] != 3:
        raise ValueError("positions debe tener forma (N, 3)")
    if velocities.shape != positions.shape or masses.shape != (len(positions),):
        raise ValueError("velocities y masses deben coincidir con positions")
    if len(positions) == 0 or not np.all(np.isfinite(positions)):
        raise ValueError("se requieren posiciones finitas y N > 0")
    if np.any(masses <= 0) or steps < 0 or dt <= 0 or epsilon < 0 or theta < 0:
        raise ValueError("parámetros inválidos")

    tiempos = {"tree_seconds": 0.0, "force_seconds": 0.0, "integration_seconds": 0.0}
    if steps == 0:
        tiempos["wall_seconds"] = 0.0
        return positions, velocities, tiempos

    def fuerza_en(pos):
        t0 = perf_counter()
        tree = arbol.construir(pos, masses, leaf_capacity, max_depth)
        tiempos["tree_seconds"] += perf_counter() - t0
        acc = motor.aceleraciones(
            tree, theta, epsilon, particion=particion, grano=grano, tiempos=tiempos
        )
        return acc

    inicio = perf_counter()
    acc = fuerza_en(positions)
    for _ in range(steps):
        media_v = velocities + 0.5 * dt * acc
        positions += dt * media_v
        acc = fuerza_en(positions)
        velocities = media_v + 0.5 * dt * acc
    tiempos["wall_seconds"] = perf_counter() - inicio
    # La integración es lo que queda tras restar árbol y fuerzas (evita doble
    # conteo: fuerza_en ya suma sus propios tiempos).
    tiempos["integration_seconds"] = max(
        0.0,
        tiempos["wall_seconds"]
        - tiempos["tree_seconds"]
        - tiempos["force_seconds"],
    )
    return positions, velocities, tiempos


def _autochequeo():
    import numpy as np

    rng = np.random.default_rng(11)
    pos = rng.uniform(-0.5, 0.5, (30, 3))
    vel = rng.normal(0, 0.01, (30, 3))
    mas = np.full(30, 1.0 / 30)
    motor = MotorParalelo(procesos=2)
    try:
        p, v, t = simular_paralelo(pos, vel, mas, steps=2, dt=1e-3, epsilon=0.02,
                                   theta=0.5, motor=motor)
    finally:
        motor.cerrar()
    assert np.all(np.isfinite(p)) and np.all(np.isfinite(v))
    assert t["wall_seconds"] >= 0.0
    return "integracion_paralela OK"


if __name__ == "__main__":
    print(_autochequeo())
