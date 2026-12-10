"""Recorrido Barnes-Hut vectorizado (frontier por nodo).

En lugar de recorrer el árbol cuerpo a cuerpo en Python puro (lento y con GIL),
se procesa el árbol **nodo a nodo**: para cada nodo se calcula de golpe, con
NumPy, la decisión aceptar/abrir para todos los cuerpos que lo alcanzan. Así el
trabajo pesado es vectorial (sin bucle por cuerpo) y escala mucho mejor.

Debe coincidir numéricamente con `comun.recorrido.aceleraciones`.
"""

import sys
from pathlib import Path

import numpy as np

_FASES = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_FASES / "B02_arquitectura"))

from comun import arbol as _arbol  # noqa: E402


def aceleraciones_vectorizado(tree, theta, epsilon, targets=None):
    """Aceleración de cada cuerpo con criterio theta, vectorizada por nodo.

    Si `targets` se indica, sólo calcula esos índices y devuelve un arreglo del
    mismo orden que `targets` (útil para repartir cuerpos entre procesos).
    """
    if theta < 0.0 or epsilon < 0.0:
        raise ValueError("theta y epsilon deben ser no negativos")
    positions = tree.positions
    masses = tree.masses
    if targets is None:
        targets = np.arange(len(positions), dtype=np.int64)
    else:
        targets = np.asarray(targets, dtype=np.int64)
    acc = np.zeros_like(positions)
    eps2 = epsilon * epsilon

    # Pila de (nodo, indices_de_cuerpos_que_lo_evaluan).
    stack = [(0, targets)]
    while stack:
        node, who = stack.pop()
        if who.size == 0:
            continue
        count = tree.leaf_counts[node]

        if count:  # hoja: interacción cuerpo-cuerpo exacta
            start = tree.leaf_offsets[node]
            parts = tree.leaf_particles[start:start + count]            # (C,)
            pos_t = positions[who]                                      # (T,3)
            delta = positions[parts][None, :, :] - pos_t[:, None, :]    # (T,C,3)
            r2 = np.einsum("tcj,tcj->tc", delta, delta) + eps2          # (T,C)
            r2[parts[None, :] == who[:, None]] = np.inf                 # excluir self
            inv = r2 ** -1.5
            pesos = masses[parts][None, :, None] * inv[:, :, None]
            acc[who] += np.sum(delta * pesos, axis=1)
            continue

        # Nodo interno: decidir aceptar (pseudopartícula) o abrir.
        pos_t = positions[who]                                          # (T,3)
        delta = tree.centers_of_mass[node][None, :] - pos_t             # (T,3)
        r2 = np.einsum("tj,tj->t", delta, delta) + eps2                # (T,)
        dentro = np.all(np.abs(pos_t - tree.centers[node][None, :]) <= tree.half_widths[node], axis=1)
        s = 2.0 * tree.half_widths[node]
        acepta = (~dentro) & (r2 > 0.0) & (s / np.sqrt(r2) < theta)

        if np.any(acepta):
            inv = r2[acepta] ** -1.5
            acc[who[acepta]] += tree.node_masses[node] * delta[acepta] * inv[:, None]

        rechazados = who[~acepta]
        if rechazados.size:
            # Un cuerpo que abre un nodo debe visitar TODOS sus hijos existentes
            # (los cuerpos del nodo pueden estar cerca aunque el cuerpo esté fuera).
            for o in range(8):
                child = tree.children[node][o]
                if child < 0:
                    continue
                stack.append((child, rechazados))

    if targets is not None:
        return acc[np.asarray(targets, dtype=np.int64)]
    return acc


def _autochequeo():
    pos = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]], dtype=np.float64)
    mas = np.array([1.0, 1.0], dtype=np.float64)
    tree = _arbol.construir(pos, mas)
    acc = aceleraciones_vectorizado(tree, 0.5, 0.0)
    assert acc[0, 0] > 0.0 and acc[1, 0] < 0.0
    return "vectorizado OK"


if __name__ == "__main__":
    print(_autochequeo())
