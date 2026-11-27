"""Contrasta Barnes–Hut con el oráculo directo en casos pequeños."""

import sys
from time import perf_counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "S1_referencia"))
from nbody_reference import accelerations as direct_accelerations
from nbody_reference import relative_force_error
from barnes_hut import FlatOctree


THETA_PRUEBA = 0.7
ERROR_RELATIVO_MAX = 0.01
ERROR_EXACTO_MAX = 1e-14
EPSILON = 0.02


def main():
    rng = np.random.default_rng(2026)
    positions = rng.uniform(-1.0, 1.0, size=(256, 3))
    masses = rng.uniform(0.5, 1.5, size=256)
    reference = direct_accelerations(positions, masses, EPSILON)

    build_start = perf_counter()
    tree = FlatOctree(positions, masses)
    build_seconds = perf_counter() - build_start
    exact = tree.accelerations(theta=0.0, epsilon=EPSILON)
    exact_error = relative_force_error(reference, exact)
    assert exact_error <= ERROR_EXACTO_MAX, exact_error

    traversal_start = perf_counter()
    approximate = tree.accelerations(theta=THETA_PRUEBA, epsilon=EPSILON)
    traversal_seconds = perf_counter() - traversal_start
    relative_error = relative_force_error(reference, approximate)
    assert relative_error <= ERROR_RELATIVO_MAX, relative_error

    # Posiciones coincidentes se mantienen en una hoja y no subdividen sin fin.
    concentrated_positions = np.zeros((32, 3))
    concentrated_masses = np.ones(32)
    concentrated = FlatOctree(concentrated_positions, concentrated_masses)
    concentrated_acceleration = concentrated.accelerations(theta=0.5, epsilon=EPSILON)
    assert np.all(np.isfinite(concentrated_acceleration))
    assert len(concentrated.children) == 1

    print(f"nodos planos: {len(tree.children)}; cuerpos: {len(positions)}")
    print(f"tiempo de construcción: {build_seconds:.6f} s")
    print(f"tiempo de recorrido theta={THETA_PRUEBA}: {traversal_seconds:.6f} s")
    print(f"error relativo fuerza, theta=0: {exact_error:.3e} (máx. {ERROR_EXACTO_MAX:.1e})")
    print(f"error relativo fuerza, theta={THETA_PRUEBA}: {relative_error:.3e} (máx. {ERROR_RELATIVO_MAX:.1e})")
    print("cúmulo coincidente: hoja acotada y aceleraciones finitas")
    print("BARNES-HUT VALIDACIÓN OK")


if __name__ == "__main__":
    main()
