"""Octree plano y recorrido secuencial Barnes–Hut."""

import numpy as np


LEAF_CAPACITY = 8
MAX_DEPTH = 40


class FlatOctree:
    """Octree en arreglos contiguos; los nodos hoja referencian un índice plano."""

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
        if self.root_half == 0.0:
            self.root_half = 1.0
        else:
            self.root_half = np.nextafter(self.root_half, np.inf)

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

    def accelerations(self, theta, epsilon):
        """Recorre el árbol para cada cuerpo; theta=0 abre todos los nodos internos."""
        if theta < 0 or epsilon < 0:
            raise ValueError("theta y epsilon deben ser no negativos")
        result = np.zeros_like(self.positions)
        for target, position in enumerate(self.positions):
            acceleration = np.zeros(3, dtype=np.float64)
            stack = [0]
            while stack:
                node = stack.pop()
                count = self.leaf_counts[node]
                if count:
                    start = self.leaf_offsets[node]
                    for other in self.leaf_particles[start : start + count]:
                        if other == target:
                            continue
                        delta = self.positions[other] - position
                        distance_squared = float(np.dot(delta, delta) + epsilon**2)
                        acceleration += self.masses[other] * delta / distance_squared**1.5
                    continue

                delta = self.centers_of_mass[node] - position
                distance_squared = float(np.dot(delta, delta) + epsilon**2)
                contains_target = np.all(np.abs(position - self.centers[node]) <= self.half_widths[node])
                if not contains_target and distance_squared > 0.0 and (
                    2.0 * self.half_widths[node] / np.sqrt(distance_squared) < theta
                ):
                    acceleration += self.node_masses[node] * delta / distance_squared**1.5
                else:
                    stack.extend(child for child in self.children[node] if child >= 0)
            result[target] = acceleration
        return result


def barnes_hut_accelerations(positions, masses, theta, epsilon,
                             leaf_capacity=LEAF_CAPACITY, max_depth=MAX_DEPTH):
    tree = FlatOctree(positions, masses, leaf_capacity, max_depth)
    return tree.accelerations(theta, epsilon), tree
