"""Integrador leapfrog kick-drift-kick sobre fuerzas Barnes-Hut.

`simular` recibe estado inicial y devuelve estado final y tiempos por fase
(construcción de árbol, recorrido de fuerzas, integración). El integrador no
conoce detalles del árbol: usa arbol.construir + recorrido.aceleraciones.
"""

from time import perf_counter

import numpy as np

from . import arbol as _arbol
from . import recorrido as _recorrido


def simular(positions, velocities, masses, steps, dt, epsilon, theta,
            leaf_capacity=_arbol.LEAF_CAPACITY, max_depth=_arbol.MAX_DEPTH):
    """Ejecuta kick-drift-kick y devuelve (posiciones, velocidades, tiempos)."""
    positions = np.asarray(positions, dtype=np.float64).copy()
    velocities = np.asarray(velocities, dtype=np.float64).copy()
    masses = np.asarray(masses, dtype=np.float64)
    if positions.ndim != 2 or positions.shape[1] != 3:
        raise ValueError("positions debe tener forma (N, 3)")
    if velocities.shape != positions.shape or masses.shape != (len(positions),):
        raise ValueError("velocities y masses deben coincidir con positions")
    if len(positions) == 0 or not np.all(np.isfinite(positions)):
        raise ValueError("se requieren posiciones finitas y N > 0")
    if not np.all(np.isfinite(velocities)) or not np.all(np.isfinite(masses)):
        raise ValueError("velocidades y masas deben ser finitas")
    if np.any(masses <= 0) or steps < 0 or dt <= 0 or epsilon < 0 or theta < 0:
        raise ValueError("masas positivas, pasos no negativos y parámetros válidos requeridos")

    timings = {"tree_build_seconds": 0.0, "force_seconds": 0.0, "integration_seconds": 0.0}
    if steps == 0:
        timings["wall_seconds"] = 0.0
        return positions, velocities, timings

    def fuerza_en(current_positions):
        build_start = perf_counter()
        tree = _arbol.construir(current_positions, masses, leaf_capacity, max_depth)
        timings["tree_build_seconds"] += perf_counter() - build_start
        force_start = perf_counter()
        acceleration = _recorrido.aceleraciones(tree, theta, epsilon)
        timings["force_seconds"] += perf_counter() - force_start
        return acceleration

    run_start = perf_counter()
    acceleration = fuerza_en(positions)
    for _ in range(steps):
        integration_start = perf_counter()
        half_velocity = velocities + 0.5 * dt * acceleration
        positions += dt * half_velocity
        acceleration = fuerza_en(positions)
        velocities = half_velocity + 0.5 * dt * acceleration
        timings["integration_seconds"] += perf_counter() - integration_start
    timings["wall_seconds"] = perf_counter() - run_start
    timings["integration_seconds"] = max(
        0.0,
        timings["wall_seconds"] - timings["tree_build_seconds"] - timings["force_seconds"],
    )
    return positions, velocities, timings


def _autochequeo():
    pos = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]], dtype=np.float64)
    vel = np.zeros_like(pos)
    mas = np.array([1.0, 1.0], dtype=np.float64)
    p, v, t = simular(pos, vel, mas, steps=1, dt=1e-3, epsilon=0.01, theta=0.5)
    assert np.all(np.isfinite(p)) and np.all(np.isfinite(v))
    assert t["wall_seconds"] >= 0.0
    return "integracion OK"


if __name__ == "__main__":
    print(_autochequeo())
