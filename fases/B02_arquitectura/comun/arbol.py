"""Construcción del octree plano con arreglos contiguos e índices enteros.

El árbol se guarda en arrays paralelos indexados por id de nodo (int64):
- centers (M,3), half_widths (M,), children (M,8), node_masses (M,),
- centers_of_mass (M,3), leaf_offsets (M,), leaf_counts (M,),
- leaf_particles (K,) con índices de cuerpo contiguos.
No hay punteros: los hijos se guardan como índices enteros; -1 = vacío.
"""

import numpy as np

LEAF_CAPACITY = 8
MAX_DEPTH = 40


class FlatOctree:
    """Octree en arreglos contiguos; las hojas referencian `leaf_particles`."""

    def __init__(self, positions, masses, leaf_capacity=LEAF_CAPACITY, max_depth=MAX_DEPTH):
        self.positions = np.asarray(positions, dtype=np.float64)
        self.masses = np.asarray(masses, dtype=np.float64)
        if self.positions.ndim != 2 or self.positions.shape[1] != 3:
            raise ValueError("positions debe tener forma (N, 3)")
        if self.masses.shape != (len(self.positions),) or len(self.positions) == 0:
            raise ValueError("se requiere una masa por cuerpo y N > 0")
        if not np.all(np.isfinite(self.positions)) or not np.all(np.isfinite(self.masses)):
            raise ValueError("posiciones y masas deben ser finitas")
        if np.any(self.masses <= 0) or leaf_capacity < 1 or max_depth < 1:
            raise ValueError("masas, capacidad de hoja y profundidad deben ser positivos")

        bounds_min = self.positions.min(axis=0)
        bounds_max = self.positions.max(axis=0)
        self.root_center = 0.5 * (bounds_min + bounds_max)
        self.root_half = 0.5 * float(np.max(bounds_max - bounds_min))
        self.root_half = 1.0 if self.root_half == 0.0 else np.nextafter(self.root_half, np.inf)

        self.centers = []
        self.half_widths = []
        self.children = []
        self.node_masses = []
        self.centers_of_mass = []
        self.leaf_offsets = []
        self.leaf_counts = []
        leaf_particles = []
        self._build_node(
            np.arange(len(self.positions), dtype=np.int64),
            self.root_center.copy(), self.root_half, 0,
            leaf_capacity, max_depth, leaf_particles,
        )
        self.leaf_particles = np.asarray(leaf_particles, dtype=np.int64)
        self.centers = np.asarray(self.centers, dtype=np.float64)
        self.half_widths = np.asarray(self.half_widths, dtype=np.float64)
        self.children = np.asarray(self.children, dtype=np.int64)
        self.node_masses = np.asarray(self.node_masses, dtype=np.float64)
        self.centers_of_mass = np.asarray(self.centers_of_mass, dtype=np.float64)
        self.leaf_offsets = np.asarray(self.leaf_offsets, dtype=np.int64)
        self.leaf_counts = np.asarray(self.leaf_counts, dtype=np.int64)

    @property
    def num_nodos(self):
        return len(self.children)

    def _build_node(self, body_ids, center, half_width, depth,
                    leaf_capacity, max_depth, leaf_particles):
        node = len(self.children)
        self.centers.append(center)
        self.half_widths.append(half_width)
        self.children.append([-1] * 8)
        node_mass = float(np.sum(self.masses[body_ids]))
        self.node_masses.append(node_mass)
        self.centers_of_mass.append(
            np.sum(self.positions[body_ids] * self.masses[body_ids, None], axis=0) / node_mass
        )
        self.leaf_offsets.append(-1)
        self.leaf_counts.append(0)

        same_position = np.all(self.positions[body_ids] == self.positions[body_ids[0]])
        if len(body_ids) <= leaf_capacity or depth >= max_depth or same_position:
            self.leaf_offsets[node] = len(leaf_particles)
            self.leaf_counts[node] = len(body_ids)
            leaf_particles.extend(body_ids.tolist())
            return node

        octants = ((self.positions[body_ids] >= center) * (1, 2, 4)).sum(axis=1)
        for octant in range(8):
            members = body_ids[octants == octant]
            if len(members) == 0:
                continue
            offset = np.array([bool(octant & bit) for bit in (1, 2, 4)])
            child_center = center + np.where(offset, 0.5, -0.5) * half_width
            child = self._build_node(
                members, child_center, 0.5 * half_width, depth + 1,
                leaf_capacity, max_depth, leaf_particles,
            )
            self.children[node][octant] = child
        return node


def construir(positions, masses, leaf_capacity=LEAF_CAPACITY, max_depth=MAX_DEPTH):
    """Fachada de construcción: devuelve un FlatOctree."""
    return FlatOctree(positions, masses, leaf_capacity, max_depth)


def _autochequeo():
    pos = np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0], [-1.0, -1.0, -1.0]], dtype=np.float64)
    mas = np.full(3, 1.0 / 3.0)
    tree = construir(pos, mas)
    assert tree.num_nodos >= 1
    assert tree.children.dtype == np.int64 and tree.leaf_particles.dtype == np.int64
    assert abs(tree.node_masses[0] - 1.0) < 1e-12
    return "arbol OK"


if __name__ == "__main__":
    print(_autochequeo())
