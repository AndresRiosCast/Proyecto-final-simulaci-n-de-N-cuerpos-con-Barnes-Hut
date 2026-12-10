"""B02-S5: demo de modificacion en caliente (<5 min) para la sustentation.

Muestra como cambiar theta, epsilon y N sin tocar la logica, midiendo el efecto
sobre error vs oraculo exacto y tiempo. Sirve como guion reproducible.
"""

import sys
from pathlib import Path
from time import perf_counter

import numpy as np

FASE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FASE_ROOT))

from comun import arbol, parametros, recorrido  # noqa: E402


def oraculo(pos, mas, eps):
    d = pos[None, :, :] - pos[:, None, :]
    r2 = np.sum(d * d, axis=2) + eps**2
    np.fill_diagonal(r2, np.inf)
    pesos = mas[None, :] * r2**-1.5
    return np.sum(d * pesos[:, :, None], axis=1)


def medir(pos, mas, theta, eps):
    tree = arbol.construir(pos, mas)
    t0 = perf_counter()
    acc = recorrido.aceleraciones(tree, theta, eps)
    dt = perf_counter() - t0
    exacta = oraculo(pos, mas, eps)
    err = np.linalg.norm(acc - exacta) / np.linalg.norm(exacta)
    return err, dt


def main():
    n = 300
    rng = np.random.default_rng(parametros.SEED)
    pos = rng.uniform(-1.0, 1.0, size=(n, 3))
    mas = np.full(n, 1.0 / n)

    print(f"Demo de modificacion en caliente (N={n})")
    print(f"{'theta':>8} {'epsilon':>10} {'error_rel':>12} {'tiempo_s':>10}")
    for theta in (0.0, 0.5, 1.0, 1.5):
        err, dt = medir(pos, mas, theta, parametros.EPSILON)
        print(f"{theta:8.2f} {parametros.EPSILON:10.3f} {err:12.3e} {dt:10.4f}")

    print("\nEfecto de epsilon (theta fijo = 0.5):")
    for eps in (0.001, 0.01, 0.1, 1.0):
        err, dt = medir(pos, mas, 0.5, eps)
        print(f"{0.5:8.2f} {eps:10.3f} {err:12.3e} {dt:10.4f}")

    print("\nRecetas (ver GUIA.md):")
    print("  cambiar theta   -> pasar otro valor a recorrido.aceleraciones(tree, theta, eps)")
    print("  cambiar epsilon -> pasar otro valor a recorrido.aceleraciones(tree, theta, eps)")
    print("  cambiar N       -> parametros.Parametros(n=...) o cambiar n arriba")
    print("DEMO OK")


if __name__ == "__main__":
    main()
