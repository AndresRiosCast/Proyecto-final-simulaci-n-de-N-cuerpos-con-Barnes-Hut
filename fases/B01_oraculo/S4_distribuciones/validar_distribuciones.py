"""Valida reproducibilidad, propiedades y compatibilidad de las distribuciones."""

import sys
from pathlib import Path

import numpy as np

phase_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(phase_root / "S3_leapfrog_barnes_hut"))

from distribuciones import DISTRIBUCIONES, colision_dos_galaxias, concentracion_extrema, generar, plummer_denso, uniforme
from simulation import simulate


BODY_COUNT = 64
SEED = 2026
SIMULATION_STEPS = 2
SIMULATION_DT = 1e-3
SIMULATION_EPSILON = 0.02


def _assert_valid_state(positions, velocities, masses):
    assert positions.shape == (BODY_COUNT, 3)
    assert velocities.shape == positions.shape
    assert masses.shape == (BODY_COUNT,)
    assert np.all(np.isfinite(positions))
    assert np.all(np.isfinite(velocities))
    assert np.all(masses > 0.0)
    assert np.isclose(masses.sum(), 1.0)


def main():
    generators = (uniforme, plummer_denso, colision_dos_galaxias, concentracion_extrema)
    summaries = []
    for generator in generators:
        positions, velocities, masses = generator(BODY_COUNT, SEED)
        repeated_positions, repeated_velocities, repeated_masses = generator(BODY_COUNT, SEED)
        _assert_valid_state(positions, velocities, masses)
        assert np.array_equal(positions, repeated_positions)
        assert np.array_equal(velocities, repeated_velocities)
        assert np.array_equal(masses, repeated_masses)
        summaries.append((generator.__name__, float(np.median(np.linalg.norm(positions, axis=1)))))

    uniform_positions, _, _ = uniforme(BODY_COUNT, SEED)
    plummer_positions, _, _ = plummer_denso(BODY_COUNT, SEED)
    assert np.median(np.linalg.norm(plummer_positions, axis=1)) < np.median(np.linalg.norm(uniform_positions, axis=1))

    collision_positions, collision_velocities, _ = colision_dos_galaxias(BODY_COUNT, SEED)
    assert collision_positions[: BODY_COUNT // 2, 0].mean() < 0.0
    assert collision_positions[BODY_COUNT // 2 :, 0].mean() > 0.0
    assert collision_velocities[: BODY_COUNT // 2, 0].mean() > 0.0
    assert collision_velocities[BODY_COUNT // 2 :, 0].mean() < 0.0

    extreme_positions, _, _ = concentracion_extrema(BODY_COUNT, SEED)
    assert np.max(np.linalg.norm(extreme_positions[:-1], axis=1)) < 1e-3
    assert np.array_equal(extreme_positions[-1], np.array([1.0, 0.0, 0.0]))

    for name in DISTRIBUCIONES:
        positions, velocities, masses = generar(name, 16, SEED)
        final_positions, final_velocities, _ = simulate(
            positions, velocities, masses, SIMULATION_STEPS, SIMULATION_DT, SIMULATION_EPSILON, theta=0.5,
        )
        assert np.all(np.isfinite(final_positions))
        assert np.all(np.isfinite(final_velocities))

    print(f"distribuciones validadas: {', '.join(DISTRIBUCIONES)}")
    for name, median_radius in summaries:
        print(f"{name}: radio mediano {median_radius:.6e}")
    print(f"compatibilidad con S3: {len(DISTRIBUCIONES)} distribuciones, {SIMULATION_STEPS} pasos")
    print("DISTRIBUCIONES VALIDACIÓN OK")


if __name__ == "__main__":
    main()
