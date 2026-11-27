"""Referencia secuencial para validar futuras implementaciones paralelas."""

import numpy as np


G = 1.0


def accelerations(positions, masses, epsilon):
    """Calcula aceleraciones O(N²) con suavizado Plummer."""
    positions = np.asarray(positions, dtype=np.float64)
    masses = np.asarray(masses, dtype=np.float64)
    if positions.ndim != 2 or positions.shape[1] != 3:
        raise ValueError("positions debe tener forma (N, 3)")
    if masses.shape != (len(positions),):
        raise ValueError("masses debe tener forma (N,)")
    if epsilon < 0 or not np.all(np.isfinite(positions)):
        raise ValueError("posiciones finitas y epsilon no negativo requeridos")
    if not np.all(np.isfinite(masses)) or np.any(masses <= 0):
        raise ValueError("las masas deben ser finitas y positivas")

    displacement = positions[None, :, :] - positions[:, None, :]
    distance_squared = np.sum(displacement * displacement, axis=2) + epsilon**2
    np.fill_diagonal(distance_squared, np.inf)
    inverse_distance_cubed = distance_squared**-1.5
    return G * np.sum(
        displacement * (masses[None, :, None] * inverse_distance_cubed[:, :, None]),
        axis=1,
    )


def relative_force_error(reference, candidate):
    """Error relativo L2 global, estable también cuando la referencia es cero."""
    reference = np.asarray(reference, dtype=np.float64)
    candidate = np.asarray(candidate, dtype=np.float64)
    if reference.shape != candidate.shape:
        raise ValueError("las fuerzas comparadas deben tener la misma forma")
    denominator = np.linalg.norm(reference.ravel())
    difference = np.linalg.norm((candidate - reference).ravel())
    if denominator == 0:
        return 0.0 if difference == 0 else float("inf")
    return float(difference / denominator)


def total_energy(positions, velocities, masses, epsilon):
    """Energía cinética más potencial, contando cada pareja una sola vez."""
    positions = np.asarray(positions, dtype=np.float64)
    velocities = np.asarray(velocities, dtype=np.float64)
    masses = np.asarray(masses, dtype=np.float64)
    kinetic = 0.5 * np.sum(masses[:, None] * velocities**2)
    potential = 0.0
    for first in range(len(masses)):
        delta = positions[first + 1 :] - positions[first]
        distance = np.sqrt(np.sum(delta * delta, axis=1) + epsilon**2)
        potential -= G * masses[first] * np.sum(masses[first + 1 :] / distance)
    return float(kinetic + potential)


def leapfrog_step(positions, velocities, masses, dt, epsilon):
    """Un paso kick-drift-kick de leapfrog (velocidad en tiempo entero)."""
    acceleration = accelerations(positions, masses, epsilon)
    half_velocity = velocities + 0.5 * dt * acceleration
    new_positions = positions + dt * half_velocity
    new_acceleration = accelerations(new_positions, masses, epsilon)
    new_velocities = half_velocity + 0.5 * dt * new_acceleration
    return new_positions, new_velocities
