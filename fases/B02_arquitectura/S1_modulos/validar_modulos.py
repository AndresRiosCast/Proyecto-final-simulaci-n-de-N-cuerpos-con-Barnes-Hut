"""Valida B02-S1: módulos separados y resultado numérico correcto.

1) Cada módulo del paquete `comun` es importable y tiene su responsabilidad.
2) El recorrido Barnes-Hut con theta=0 coincide con el oráculo O(N^2).
3) theta>0 se mantiene dentro de la tolerancia de aproximación.
4) Los arreglos son planos con índices enteros (int64/uint64).
"""

import sys
from pathlib import Path

import numpy as np

FASE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FASE_ROOT))

from comun import arbol, integracion, morton, parametros, particionado, recorrido  # noqa: E402

SEED = parametros.SEED
N = 200
THETA_APROX = 0.5
ERROR_EXACTO_MAX = 1e-12
ERROR_APROX_MAX = 0.10
ENERGIA_REL_MAX = 1e-6


def oraculo_aceleraciones(positions, masses, epsilon):
    """Fuerza gravitacional directa O(N^2) con suavizado Plummer (G=1)."""
    displacement = positions[None, :, :] - positions[:, None, :]
    distance_squared = np.sum(displacement * displacement, axis=2) + epsilon**2
    np.fill_diagonal(distance_squared, np.inf)
    inverse_cubed = distance_squared ** -1.5
    return np.sum(displacement * (masses[None, :, None] * inverse_cubed[:, :, None]), axis=1)


def energia(positions, velocities, masses, epsilon):
    """Energía total (cinética + potencial suavizada)."""
    kinetic = 0.5 * np.sum(masses[:, None] * velocities**2)
    displacement = positions[None, :, :] - positions[:, None, :]
    r2 = np.sum(displacement * displacement, axis=2) + epsilon**2
    np.fill_diagonal(r2, np.inf)
    potential = -np.sum(masses[:, None] * masses[None, :] / np.sqrt(r2)) / 2.0
    return kinetic + potential


def generar_nube(n, seed):
    rng = np.random.default_rng(seed)
    positions = rng.uniform(-1.0, 1.0, size=(n, 3))
    velocities = rng.normal(0.0, 0.02, size=(n, 3))
    masses = np.full(n, 1.0 / n)
    return positions, velocities, masses


def main():
    checks = []
    pos, vel, mas = generar_nube(N, SEED)

    # 1) Módulos separados e importables con su tipo de arreglo plano.
    tree = arbol.construir(pos, mas)
    assert isinstance(tree.children, np.ndarray) and tree.children.dtype == np.int64
    assert tree.leaf_particles.dtype == np.int64
    checks.append(("modulos separados + arreglos int64", True))

    # 2) theta=0 vs oráculo exacto.
    acc_exacta = oraculo_aceleraciones(pos, mas, parametros.EPSILON)
    acc_bh0 = recorrido.aceleraciones(tree, theta=0.0, epsilon=parametros.EPSILON)
    err_exacto = np.linalg.norm(acc_bh0 - acc_exacta) / np.linalg.norm(acc_exacta)
    checks.append((f"theta=0 error relativo < {ERROR_EXACTO_MAX:g}", err_exacto < ERROR_EXACTO_MAX))

    # 3) theta>0 dentro de tolerancia.
    acc_bh = recorrido.aceleraciones(tree, theta=THETA_APROX, epsilon=parametros.EPSILON)
    err_aprox = np.linalg.norm(acc_bh - acc_exacta) / np.linalg.norm(acc_exacta)
    checks.append((f"theta={THETA_APROX} error relativo < {ERROR_APROX_MAX:g}", err_aprox < ERROR_APROX_MAX))

    # 4) Conservación de energía con el integrador del paquete.
    e0 = energia(pos, vel, mas, parametros.EPSILON)
    p2, v2, t = integracion.simular(pos, vel, mas, steps=20, dt=parametros.DT,
                                    epsilon=parametros.EPSILON, theta=THETA_APROX)
    e1 = energia(p2, v2, mas, parametros.EPSILON)
    deriva = abs((e1 - e0) / e0)
    checks.append((f"deriva de energía < {ENERGIA_REL_MAX:g}", deriva < ENERGIA_REL_MAX))

    # 5) Particionado y Morton trabajan con índices enteros.
    bloques = particionado.repartir_bloques(N, 4)
    perm = morton.orden_morton(pos)
    checks.append(("particionado+morton con índices int64",
                   bloques.dtype == np.int64 and perm.dtype == np.int64))

    print(f"B02-S1 validacion: N={N} seed={SEED}")
    print(f"  error exacto (theta=0): {err_exacto:.3e}")
    print(f"  error aprox  (theta={THETA_APROX}): {err_aprox:.3e}")
    print(f"  deriva de energia:      {deriva:.3e}")
    ok = True
    for nombre, resultado in checks:
        print(f"  [{'PASS' if resultado else 'FAIL'}] {nombre}")
        ok = ok and resultado
    print(f"  tiempos: arbol={t['tree_build_seconds']:.4f}s fuerza={t['force_seconds']:.4f}s")
    print("B02-S1 OK" if ok else "B02-S1 FALLO")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
