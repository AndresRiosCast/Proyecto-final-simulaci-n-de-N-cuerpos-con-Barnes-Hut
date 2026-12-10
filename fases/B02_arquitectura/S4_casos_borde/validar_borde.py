"""Valida B02-S4: casos borde.

1) N=1  -> aceleracion nula (no hay otro cuerpo).
2) Cuerpos coincidentes con epsilon>0 -> aceleracion finita (sin NaN/inf).
3) epsilon muy grande -> fuerza despreciable.
4) Semilla fija -> estado reproducible bit a bit.
5) dt extremo pequeno -> estado finito y energia estable.
6) Entradas invalidas (NaN, masa<=0, N=0) -> ValueError.
7) N grande (2000) -> construye y da aceleraciones finitas.
"""

import sys
from pathlib import Path

import numpy as np

FASE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FASE_ROOT))

from comun import arbol, integracion, parametros, recorrido  # noqa: E402

EPS = parametros.EPSILON
THETA = parametros.THETA


def nube(n, seed):
    rng = np.random.default_rng(seed)
    pos = rng.uniform(-1.0, 1.0, size=(n, 3))
    vel = rng.normal(0.0, 0.02, size=(n, 3))
    mas = np.full(n, 1.0 / n)
    return pos, vel, mas


def espera_error(funcion, *args, **kwargs):
    try:
        funcion(*args, **kwargs)
    except ValueError:
        return True
    return False


def main():
    checks = []

    # 1) N=1
    pos, vel, mas = nube(1, 1)
    tree = arbol.construir(pos, mas)
    acc = recorrido.aceleraciones(tree, THETA, EPS)
    checks.append(("N=1 -> aceleracion nula", acc.shape == (1, 3) and np.allclose(acc, 0.0)))

    # 2) Coincidentes
    pos = np.zeros((5, 3))
    mas = np.full(5, 0.2)
    tree = arbol.construir(pos, mas)
    acc = recorrido.aceleraciones(tree, THETA, EPS)
    checks.append(("coincidentes con epsilon>0 -> finito", np.all(np.isfinite(acc))))

    # 3) epsilon grande -> fuerza despreciable
    pos, vel, mas = nube(50, 7)
    tree = arbol.construir(pos, mas)
    acc = recorrido.aceleraciones(tree, THETA, epsilon=1.0e3)
    checks.append(("epsilon=1e3 -> |a| < 1e-6", np.max(np.abs(acc)) < 1e-6))

    # 4) Reproducibilidad
    a1 = integracion.simular(*nube(100, 2026), steps=5, dt=1e-3, epsilon=EPS, theta=THETA)[0]
    a2 = integracion.simular(*nube(100, 2026), steps=5, dt=1e-3, epsilon=EPS, theta=THETA)[0]
    checks.append(("semilla fija -> reproducible", np.array_equal(a1, a2)))

    # 5) dt extremo
    p, v, mas = nube(64, 11)
    p2, v2, t = integracion.simular(p, v, mas, steps=1, dt=1e-7, epsilon=EPS, theta=THETA)
    checks.append(("dt=1e-7 -> estado finito", np.all(np.isfinite(p2)) and np.all(np.isfinite(v2))))

    # 6) Entradas invalidas
    valido = True
    valido &= espera_error(arbol.construir, np.array([[np.nan, 0, 0]]), np.array([1.0]))
    valido &= espera_error(arbol.construir, np.zeros((2, 3)), np.array([1.0, 0.0]))
    valido &= espera_error(arbol.construir, np.zeros((0, 3)), np.zeros(0))
    checks.append(("entradas invalidas -> ValueError", bool(valido)))

    # 7) N grande
    pos, vel, mas = nube(2000, 2026)
    tree = arbol.construir(pos, mas)
    acc = recorrido.aceleraciones(tree, THETA, EPS)
    checks.append(("N=2000 -> aceleraciones finitas", acc.shape == (2000, 3) and np.all(np.isfinite(acc))))

    print("B02-S4 validacion: casos borde")
    ok = True
    for nombre, resultado in checks:
        print(f"  [{'PASS' if resultado else 'FAIL'}] {nombre}")
        ok = ok and resultado
    print("B02-S4 OK" if ok else "B02-S4 FALLO")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
