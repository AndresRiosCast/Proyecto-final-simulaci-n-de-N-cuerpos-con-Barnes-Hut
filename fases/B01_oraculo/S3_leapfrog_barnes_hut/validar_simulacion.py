"""Valida leapfrog con fuerzas Barnes–Hut frente al oráculo."""

import sys
from pathlib import Path

import numpy as np

phase_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(phase_root / "S1_referencia"))
sys.path.insert(0, str(phase_root / "S2_barnes_hut"))

from nbody_reference import leapfrog_step, total_energy
from simulation import simulate


DT = 1e-3
STEPS = 100
ENERGY_DRIFT_MAX = 1e-8
STATE_ABS_TOLERANCE = 1e-14


def main():
    positions = np.array([[-0.5, 0, 0], [0.5, 0, 0]], dtype=float)
    velocities = np.array([[0, -0.5, 0], [0, 0.5, 0]], dtype=float)
    masses = np.ones(2)
    energy_initial = total_energy(positions, velocities, masses, 0.0)

    expected_positions = positions.copy()
    expected_velocities = velocities.copy()
    for _ in range(STEPS):
        expected_positions, expected_velocities = leapfrog_step(
            expected_positions, expected_velocities, masses, DT, 0.0,
        )

    final_positions, final_velocities, timings = simulate(
        positions, velocities, masses, STEPS, DT, 0.0, theta=0.0,
    )
    energy_final = total_energy(final_positions, final_velocities, masses, 0.0)
    energy_drift = abs(energy_final - energy_initial) / abs(energy_initial)
    assert energy_drift <= ENERGY_DRIFT_MAX, energy_drift
    assert np.allclose(final_positions, expected_positions, rtol=0.0, atol=STATE_ABS_TOLERANCE)
    assert np.allclose(final_velocities, expected_velocities, rtol=0.0, atol=STATE_ABS_TOLERANCE)
    assert all(np.isfinite(value) and value >= 0.0 for value in timings.values())

    unchanged_positions, unchanged_velocities, zero_timings = simulate(
        positions, velocities, masses, 0, DT, 0.0, theta=0.0,
    )
    assert np.array_equal(unchanged_positions, positions)
    assert np.array_equal(unchanged_velocities, velocities)
    assert all(value == 0.0 for value in zero_timings.values())

    print(f"pasos leapfrog: {STEPS}; dt: {DT}")
    print(f"deriva relativa de energía: {energy_drift:.3e} (máx. {ENERGY_DRIFT_MAX:.1e})")
    print(f"error de posición vs oráculo: {np.max(np.abs(final_positions - expected_positions)):.3e}")
    print(f"error de velocidad vs oráculo: {np.max(np.abs(final_velocities - expected_velocities)):.3e}")
    print("pasos=0: estado sin cambios")
    print("SIMULACIÓN VALIDACIÓN OK")


if __name__ == "__main__":
    main()
