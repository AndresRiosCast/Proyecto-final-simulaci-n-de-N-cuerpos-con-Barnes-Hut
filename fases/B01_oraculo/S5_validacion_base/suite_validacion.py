"""Suite reproducible de validación numérica y línea base secuencial B01."""

import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np


PHASE_ROOT = Path(__file__).resolve().parents[1]
for phase_name in ("S1_referencia", "S2_barnes_hut", "S3_leapfrog_barnes_hut", "S4_distribuciones"):
    sys.path.insert(0, str(PHASE_ROOT / phase_name))

from barnes_hut import FlatOctree
from distribuciones import DISTRIBUCIONES, generar
from nbody_reference import accelerations, relative_force_error, total_energy
from simulation import simulate


SEED = 2026
VALIDATION_N = 64
BASELINE_N = 128
BASELINE_STEPS = 10
DT = 1e-3
EPSILON = 0.02
THETA = 0.5
EXACT_FORCE_ERROR_MAX = 1e-14
APPROX_FORCE_ERROR_MAX = 0.10
ENERGY_DRIFT_MAX = 1e-8


def _force_errors(name):
    positions, _, masses = generar(name, VALIDATION_N, SEED)
    reference = accelerations(positions, masses, EPSILON)
    tree = FlatOctree(positions, masses)
    exact = tree.accelerations(theta=0.0, epsilon=EPSILON)
    approximate = tree.accelerations(theta=THETA, epsilon=EPSILON)
    return {
        "theta_0": float(relative_force_error(reference, exact)),
        "theta_0_5": float(relative_force_error(reference, approximate)),
    }


def _energy_drift():
    positions = np.array([[-0.5, 0.0, 0.0], [0.5, 0.0, 0.0]])
    velocities = np.array([[0.0, -0.5, 0.0], [0.0, 0.5, 0.0]])
    masses = np.ones(2)
    initial_energy = total_energy(positions, velocities, masses, 0.0)
    final_positions, final_velocities, _ = simulate(positions, velocities, masses, 100, DT, 0.0, theta=0.0)
    final_energy = total_energy(final_positions, final_velocities, masses, 0.0)
    assert np.all(np.isfinite(final_positions)) and np.all(np.isfinite(final_velocities))
    return float(abs(final_energy - initial_energy) / abs(initial_energy))


def _baseline():
    positions, velocities, masses = generar("uniforme", BASELINE_N, SEED)
    start = perf_counter()
    final_positions, final_velocities, timings = simulate(
        positions, velocities, masses, BASELINE_STEPS, DT, EPSILON, THETA,
    )
    wall_seconds = perf_counter() - start
    assert np.all(np.isfinite(final_positions)) and np.all(np.isfinite(final_velocities))
    return {key: float(value) for key, value in timings.items()} | {"wall_measured_seconds": float(wall_seconds)}


def run_suite():
    """Ejecuta comprobaciones y devuelve métricas serializables."""
    force_errors = {name: _force_errors(name) for name in DISTRIBUCIONES}
    for name, errors in force_errors.items():
        assert errors["theta_0"] <= EXACT_FORCE_ERROR_MAX, (name, errors)
        assert errors["theta_0_5"] <= APPROX_FORCE_ERROR_MAX, (name, errors)
    energy_drift = _energy_drift()
    assert energy_drift <= ENERGY_DRIFT_MAX, energy_drift
    return {
        "parameters": {
            "seed": SEED, "validation_n": VALIDATION_N, "baseline_n": BASELINE_N,
            "baseline_steps": BASELINE_STEPS, "dt": DT, "epsilon": EPSILON, "theta": THETA,
        },
        "force_errors": force_errors,
        "energy_drift": energy_drift,
        "baseline_timings": _baseline(),
    }


def main():
    results = run_suite()
    print("VALIDACIÓN BASE B01 OK")
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
