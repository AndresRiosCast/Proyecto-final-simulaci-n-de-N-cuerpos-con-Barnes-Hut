"""Integración leapfrog secuencial usando fuerzas Barnes–Hut."""

import argparse
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

PHASE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PHASE_ROOT / "S2_barnes_hut"))

from barnes_hut import FlatOctree


DEFAULT_N = 64
DEFAULT_STEPS = 10
DEFAULT_DT = 1e-3
DEFAULT_EPSILON = 0.02
DEFAULT_THETA = 0.5
DEFAULT_SEED = 2026


def simulate(positions, velocities, masses, steps, dt, epsilon, theta):
    """Ejecuta kick-drift-kick y devuelve estado final y tiempos por fase."""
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
        return positions, velocities, timings

    def force_at(current_positions):
        build_start = perf_counter()
        tree = FlatOctree(current_positions, masses)
        timings["tree_build_seconds"] += perf_counter() - build_start
        force_start = perf_counter()
        acceleration = tree.accelerations(theta, epsilon)
        timings["force_seconds"] += perf_counter() - force_start
        return acceleration

    run_start = perf_counter()
    acceleration = force_at(positions)
    for _ in range(steps):
        integration_start = perf_counter()
        half_velocity = velocities + 0.5 * dt * acceleration
        positions += dt * half_velocity
        acceleration = force_at(positions)
        velocities = half_velocity + 0.5 * dt * acceleration
        timings["integration_seconds"] += perf_counter() - integration_start
    timings["wall_seconds"] = perf_counter() - run_start
    timings["integration_seconds"] = max(
        0.0,
        timings["wall_seconds"] - timings["tree_build_seconds"] - timings["force_seconds"],
    )
    return positions, velocities, timings


def initial_conditions(body_count, seed):
    """Genera una nube reproducible con masa total unitaria."""
    if body_count < 1:
        raise ValueError("N debe ser positivo")
    rng = np.random.default_rng(seed)
    positions = rng.uniform(-1.0, 1.0, size=(body_count, 3))
    velocities = rng.normal(0.0, 0.02, size=(body_count, 3))
    masses = np.full(body_count, 1.0 / body_count)
    return positions, velocities, masses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=DEFAULT_N)
    parser.add_argument("--steps", type=int, default=DEFAULT_STEPS)
    parser.add_argument("--dt", type=float, default=DEFAULT_DT)
    parser.add_argument("--epsilon", type=float, default=DEFAULT_EPSILON)
    parser.add_argument("--theta", type=float, default=DEFAULT_THETA)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()

    positions, velocities, masses = initial_conditions(args.n, args.seed)
    final_positions, final_velocities, timings = simulate(
        positions, velocities, masses, args.steps, args.dt, args.epsilon, args.theta,
    )
    if not np.all(np.isfinite(final_positions)) or not np.all(np.isfinite(final_velocities)):
        raise FloatingPointError("la simulación produjo estado no finito")
    print(f"cuerpos: {args.n}; pasos: {args.steps}; semilla: {args.seed}")
    print(f"theta: {args.theta}; epsilon: {args.epsilon}; dt: {args.dt}")
    print(f"construcción de árbol: {timings['tree_build_seconds']:.6f} s")
    print(f"recorrido de fuerzas: {timings['force_seconds']:.6f} s")
    print(f"integración y gestión: {timings['integration_seconds']:.6f} s")
    print(f"tiempo total: {timings.get('wall_seconds', 0.0):.6f} s")
    print(f"estado final finito: {np.isfinite(final_positions).all() and np.isfinite(final_velocities).all()}")
    print("SIMULACIÓN OK")


if __name__ == "__main__":
    main()
