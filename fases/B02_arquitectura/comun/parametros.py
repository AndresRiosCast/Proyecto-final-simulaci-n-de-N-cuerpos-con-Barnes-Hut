"""Parámetros centralizados de la simulación. Ningún módulo fija constantes propias."""

from dataclasses import dataclass

import numpy as np

# Valores por defecto centralizados (los usan todas las versiones).
DT = 1e-3
EPSILON = 0.02
THETA = 0.5
SEED = 2026
LEAF_CAPACITY = 8
MAX_DEPTH = 40
STEPS_MEDICION = 100  # pasos usados para medir rendimiento


@dataclass(frozen=True)
class Parametros:
    """Conjunto inmutable de parámetros con validación de dominio."""

    n: int = 64
    steps: int = 10
    dt: float = DT
    epsilon: float = EPSILON
    theta: float = THETA
    seed: int = SEED
    leaf_capacity: int = LEAF_CAPACITY
    max_depth: int = MAX_DEPTH

    def __post_init__(self):
        if self.n < 1:
            raise ValueError("n debe ser positivo")
        if self.steps < 0:
            raise ValueError("steps no puede ser negativo")
        if self.dt <= 0.0:
            raise ValueError("dt debe ser positivo")
        if self.epsilon < 0.0:
            raise ValueError("epsilon debe ser no negativo")
        if self.theta < 0.0:
            raise ValueError("theta debe ser no negativo")
        if self.leaf_capacity < 1 or self.max_depth < 1:
            raise ValueError("leaf_capacity y max_depth deben ser positivos")


def fuerza_comparacion(theta):
    """theta=0 reproduce O(N^2); theta>0 activa aproximación multipolar."""
    if theta < 0.0:
        raise ValueError("theta debe ser no negativo")
    return float(theta)


def constantes():
    """Devuelve un diccionario con las constantes por defecto."""
    return {
        "DT": DT,
        "EPSILON": EPSILON,
        "THETA": THETA,
        "SEED": SEED,
        "LEAF_CAPACITY": LEAF_CAPACITY,
        "MAX_DEPTH": MAX_DEPTH,
        "STEPS_MEDICION": STEPS_MEDICION,
    }


def _autochequeo():
    p = Parametros()
    assert p.n == 64 and np.isfinite(p.dt)
    try:
        Parametros(n=0)
    except ValueError:
        pass
    else:  # pragma: no cover
        raise AssertionError("n=0 debió fallar")
    return "parametros OK"


if __name__ == "__main__":
    print(_autochequeo())
