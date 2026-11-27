"""Pruebas deterministas de fuerza y conservación para el oráculo."""

import numpy as np

from nbody_reference import accelerations, leapfrog_step, relative_force_error, total_energy


FUERZA_RELATIVA_MAX = 1e-14
DERIVA_ENERGIA_RELATIVA_MAX = 1e-8


def main():
    positions = np.array([[-0.5, 0, 0], [0.5, 0, 0]], dtype=float)
    masses = np.array([1.0, 1.0])
    epsilon = 0.0
    actual = accelerations(positions, masses, epsilon)
    expected = np.array([[1.0, 0, 0], [-1.0, 0, 0]])
    force_error = relative_force_error(expected, actual)
    assert force_error <= FUERZA_RELATIVA_MAX, force_error
    assert np.allclose(actual[0] + actual[1], 0.0, atol=1e-15)

    # Órbita circular de masas iguales: r=1, velocidad relativa=1.
    positions = np.array([[-0.5, 0, 0], [0.5, 0, 0]], dtype=float)
    velocities = np.array([[0, -0.5, 0], [0, 0.5, 0]], dtype=float)
    masses = np.ones(2)
    energy_initial = total_energy(positions, velocities, masses, epsilon)
    for _ in range(100):
        positions, velocities = leapfrog_step(positions, velocities, masses, 1e-3, epsilon)
    energy_final = total_energy(positions, velocities, masses, epsilon)
    energy_error = abs(energy_final - energy_initial) / abs(energy_initial)
    assert energy_error <= DERIVA_ENERGIA_RELATIVA_MAX, energy_error
    print(f"error relativo de fuerza: {force_error:.3e} (máx. {FUERZA_RELATIVA_MAX:.1e})")
    print(f"deriva relativa de energía: {energy_error:.3e} (máx. {DERIVA_ENERGIA_RELATIVA_MAX:.1e})")
    print("VALIDACIÓN OK")


if __name__ == "__main__":
    main()
