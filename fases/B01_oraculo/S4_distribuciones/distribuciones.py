"""Distribuciones iniciales reproducibles para la simulación de N cuerpos."""

import argparse

import numpy as np


DEFAULT_N = 128
DEFAULT_SEED = 2026
DEFAULT_PLUMMER_SCALE = 0.2
DEFAULT_GALAXY_SEPARATION = 2.0
DEFAULT_CORE_SCALE = 1e-4


def _validate_body_count(body_count):
    if body_count < 1:
        raise ValueError("N debe ser positivo")


def _masses(body_count):
    return np.full(body_count, 1.0 / body_count, dtype=np.float64)


def _random_directions(rng, body_count):
    directions = rng.normal(size=(body_count, 3))
    norms = np.linalg.norm(directions, axis=1)
    while np.any(norms == 0.0):
        directions[norms == 0.0] = rng.normal(size=(np.count_nonzero(norms == 0.0), 3))
        norms = np.linalg.norm(directions, axis=1)
    return directions / norms[:, None]


def uniforme(body_count, seed):
    """Nube uniforme en el cubo [-1, 1]^3 con velocidades pequeñas."""
    _validate_body_count(body_count)
    rng = np.random.default_rng(seed)
    positions = rng.uniform(-1.0, 1.0, size=(body_count, 3))
    velocities = rng.normal(0.0, 0.02, size=(body_count, 3))
    return positions, velocities, _masses(body_count)


def plummer_denso(body_count, seed, scale=DEFAULT_PLUMMER_SCALE):
    """Cúmulo esférico Plummer, concentrado alrededor del origen."""
    _validate_body_count(body_count)
    if scale <= 0.0:
        raise ValueError("la escala Plummer debe ser positiva")
    rng = np.random.default_rng(seed)
    uniform_radius = rng.uniform(np.finfo(np.float64).eps, 1.0 - np.finfo(np.float64).eps, body_count)
    radii = scale / np.sqrt(uniform_radius ** (-2.0 / 3.0) - 1.0)
    positions = _random_directions(rng, body_count) * radii[:, None]
    velocities = rng.normal(0.0, 0.03, size=(body_count, 3))
    return positions, velocities, _masses(body_count)


def colision_dos_galaxias(body_count, seed, separation=DEFAULT_GALAXY_SEPARATION):
    """Dos cúmulos Plummer que se aproximan a lo largo del eje x."""
    _validate_body_count(body_count)
    if separation <= 0.0:
        raise ValueError("la separación debe ser positiva")
    rng = np.random.default_rng(seed)
    split = body_count // 2
    counts = (split, body_count - split)
    position_parts = []
    velocity_parts = []
    for count, direction in zip(counts, (-1.0, 1.0)):
        if count == 0:
            continue
        local_seed = int(rng.integers(0, np.iinfo(np.uint64).max, dtype=np.uint64))
        positions, velocities, _ = plummer_denso(count, local_seed)
        positions[:, 0] += direction * separation / 2.0
        velocities[:, 0] -= direction * 0.15
        position_parts.append(positions)
        velocity_parts.append(velocities)
    return np.vstack(position_parts), np.vstack(velocity_parts), _masses(body_count)


def concentracion_extrema(body_count, seed, core_scale=DEFAULT_CORE_SCALE):
    """Núcleo muy compacto; para N>1 conserva un único cuerpo periférico."""
    _validate_body_count(body_count)
    if core_scale <= 0.0:
        raise ValueError("la escala del núcleo debe ser positiva")
    rng = np.random.default_rng(seed)
    positions = rng.normal(0.0, core_scale, size=(body_count, 3))
    velocities = rng.normal(0.0, core_scale, size=(body_count, 3))
    if body_count > 1:
        positions[-1] = (1.0, 0.0, 0.0)
        velocities[-1] = (0.0, 0.05, 0.0)
    return positions, velocities, _masses(body_count)


DISTRIBUCIONES = {
    "uniforme": uniforme,
    "plummer": plummer_denso,
    "colision": colision_dos_galaxias,
    "extrema": concentracion_extrema,
}


def generar(nombre, body_count, seed):
    """Genera una distribución por nombre con parámetros centralizados."""
    try:
        generator = DISTRIBUCIONES[nombre]
    except KeyError as error:
        raise ValueError(f"distribución desconocida: {nombre}") from error
    return generator(body_count, seed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--distribucion", choices=sorted(DISTRIBUCIONES), default="uniforme")
    parser.add_argument("--n", type=int, default=DEFAULT_N)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()

    positions, velocities, masses = generar(args.distribucion, args.n, args.seed)
    radius = np.linalg.norm(positions, axis=1)
    print(f"distribución: {args.distribucion}; cuerpos: {args.n}; semilla: {args.seed}")
    print(f"masa total: {masses.sum():.16f}")
    print(f"radio mediano: {np.median(radius):.6e}; radio máximo: {radius.max():.6e}")
    print(f"estado finito: {np.isfinite(positions).all() and np.isfinite(velocities).all()}")


if __name__ == "__main__":
    main()
