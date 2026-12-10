"""Recorrido del árbol con criterio theta y cálculo de aceleraciones.

Se separa de la construcción (arbol.py): aquí solo se recorre y se decide
aceptar un nodo como pseudopartícula (s/D < theta) o abrirlo.
"""

import numpy as np

from . import arbol as _arbol


def aceleraciones(tree, theta, epsilon):
    """Aceleración gravitacional de cada cuerpo (G=1) con suavizado Plummer.

    theta=0 abre todos los nodos internos (recorrido exacto, coste O(N log N)
    dominado por las hojas); theta>0 acepta pseudopartículas lejanas.
    """
    if theta < 0.0 or epsilon < 0.0:
        raise ValueError("theta y epsilon deben ser no negativos")
    positions = tree.positions
    masses = tree.masses
    result = np.zeros_like(positions)
    for target, position in enumerate(positions):
        acceleration = np.zeros(3, dtype=np.float64)
        stack = [0]
        while stack:
            node = stack.pop()
            count = tree.leaf_counts[node]
            if count:
                start = tree.leaf_offsets[node]
                for other in tree.leaf_particles[start:start + count]:
                    if other == target:
                        continue
                    delta = positions[other] - position
                    distance_squared = float(np.dot(delta, delta) + epsilon**2)
                    acceleration += masses[other] * delta / distance_squared**1.5
                continue

            delta = tree.centers_of_mass[node] - position
            distance_squared = float(np.dot(delta, delta) + epsilon**2)
            contains_target = np.all(np.abs(position - tree.centers[node]) <= tree.half_widths[node])
            if not contains_target and distance_squared > 0.0 and (
                2.0 * tree.half_widths[node] / np.sqrt(distance_squared) < theta
            ):
                acceleration += tree.node_masses[node] * delta / distance_squared**1.5
            else:
                stack.extend(child for child in tree.children[node] if child >= 0)
        result[target] = acceleration
    return result


def barnes_hut_accelerations(positions, masses, theta, epsilon,
                             leaf_capacity=_arbol.LEAF_CAPACITY, max_depth=_arbol.MAX_DEPTH):
    """Atajo: construye el árbol y devuelve (aceleraciones, árbol)."""
    tree = _arbol.construir(positions, masses, leaf_capacity, max_depth)
    return aceleraciones(tree, theta, epsilon), tree


def _autochequeo():
    # Un cuerpo debe sentir la aceleración del otro en dirección correcta.
    pos = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]], dtype=np.float64)
    mas = np.array([1.0, 1.0], dtype=np.float64)
    tree = _arbol.construir(pos, mas)
    acc = aceleraciones(tree, theta=0.5, epsilon=0.0)
    assert acc[0, 0] > 0.0 and acc[1, 0] < 0.0
    return "recorrido OK"


if __name__ == "__main__":
    print(_autochequeo())
