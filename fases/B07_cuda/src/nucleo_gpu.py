"""Núcleo Barnes-Hut en GPU con numba.cuda (B07).

Estrategia (árbol en CPU + recorrido en GPU):
  1. El octree plano se construye en CPU con arreglos contiguos
     (`comun.arbol.FlatOctree`), igual que en B02/B03.
  2. Los arreglos planos se copian a la GPU como arreglos de dispositivo.
  3. Cada **hilo de GPU** procesa UN cuerpo objetivo y recorre el árbol con una
     **pila explícita local** (sin recursión), aplicando el criterio theta.
  4. Se devuelven las aceleraciones; la integración leapfrog se hace en CPU.

El cálculo reproduce, operación a operación, el de B04/B05 (`recorrido.c`) y el
de B02 (`recorrido.py`): mismo suavizado Plummer `r2 = |d|^2 + eps^2`, mismo
factor `m / (r2 * sqrt(r2))` y mismo criterio `2*half / sqrt(r2) < theta` con la
condición de no contener al objetivo.
"""

import math
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))            # fases/B07_cuda
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "B02_arquitectura"))

import cuda_compat  # noqa: E402

CUDA_DISPONIBLE = cuda_compat.ensure_cuda()

from numba import cuda, int32, float64  # noqa: E402

from comun import arbol as _arbol  # noqa: E402

STACK_SIZE = 384        # igual que C: 64 + MAX_DEPTH(40)*8 = 384
THREADS_POR_BLOQUE = 128


# ---------------------------------------------------------------------------
# Kernel
# ---------------------------------------------------------------------------
@cuda.jit
def _kernel_fuerzas(pos, mass, n,
                    centers, half_widths, children,
                    node_mass, com,
                    leaf_off, leaf_cnt, leaf_part,
                    theta, eps2, acc):
    """Un hilo por cuerpo objetivo; recorrido iterativo con pila explícita."""
    target = cuda.grid(1)
    if target >= n:
        return

    xi = pos[target, 0]
    yi = pos[target, 1]
    zi = pos[target, 2]
    axi = 0.0
    ayi = 0.0
    azi = 0.0

    stack = cuda.local.array(STACK_SIZE, dtype=int32)
    top = 0
    stack[top] = 0          # raíz
    top += 1

    while top > 0:
        top -= 1
        node = stack[top]
        cnt = leaf_cnt[node]
        if cnt > 0:                                  # hoja: suma directa
            start = leaf_off[node]
            for k in range(cnt):
                j = leaf_part[start + k]
                if j == target:
                    continue
                dx = pos[j, 0] - xi
                dy = pos[j, 1] - yi
                dz = pos[j, 2] - zi
                r2 = dx * dx + dy * dy + dz * dz + eps2
                inv = mass[j] / (r2 * math.sqrt(r2))
                axi += dx * inv
                ayi += dy * inv
                azi += dz * inv
            continue

        # nodo interno: ¿aceptar como pseudopartícula?
        dx = com[node, 0] - xi
        dy = com[node, 1] - yi
        dz = com[node, 2] - zi
        r2 = dx * dx + dy * dy + dz * dz + eps2
        hw = half_widths[node]
        inside = (abs(xi - centers[node, 0]) <= hw and
                  abs(yi - centers[node, 1]) <= hw and
                  abs(zi - centers[node, 2]) <= hw)
        if (not inside) and r2 > 0.0 and (2.0 * hw / math.sqrt(r2) < theta):
            inv = node_mass[node] / (r2 * math.sqrt(r2))
            axi += dx * inv
            ayi += dy * inv
            azi += dz * inv
        else:
            for o in range(8):
                ch = children[node, o]
                if ch >= 0:
                    stack[top] = ch
                    top += 1

    acc[target, 0] = axi
    acc[target, 1] = ayi
    acc[target, 2] = azi


# ---------------------------------------------------------------------------
# Subida de arreglos del árbol a la GPU
# ---------------------------------------------------------------------------
class ArbolGPU:
    """Vista de dispositivo de un FlatOctree (arreglos planos en int32/float64)."""

    def __init__(self, tree):
        self.n = len(tree.positions)
        self.centers = cuda.to_device(np.ascontiguousarray(tree.centers, dtype=np.float64))
        self.half_widths = cuda.to_device(np.ascontiguousarray(tree.half_widths, dtype=np.float64))
        self.children = cuda.to_device(np.ascontiguousarray(tree.children, dtype=np.int32))
        self.node_mass = cuda.to_device(np.ascontiguousarray(tree.node_masses, dtype=np.float64))
        self.com = cuda.to_device(np.ascontiguousarray(tree.centers_of_mass, dtype=np.float64))
        self.leaf_off = cuda.to_device(np.ascontiguousarray(tree.leaf_offsets, dtype=np.int32))
        self.leaf_cnt = cuda.to_device(np.ascontiguousarray(tree.leaf_counts, dtype=np.int32))
        self.leaf_part = cuda.to_device(np.ascontiguousarray(tree.leaf_particles, dtype=np.int32))


def _lanzar(df_pos, df_mass, n, g, theta, eps, df_acc=None):
    if df_acc is None:
        df_acc = cuda.device_array((n, 3), dtype=np.float64)
    blocks = (n + THREADS_POR_BLOQUE - 1) // THREADS_POR_BLOQUE
    _kernel_fuerzas[blocks, THREADS_POR_BLOQUE](
        df_pos, df_mass, n,
        g.centers, g.half_widths, g.children, g.node_mass, g.com,
        g.leaf_off, g.leaf_cnt, g.leaf_part,
        float(theta), float(eps * eps), df_acc,
    )
    return df_acc


# ---------------------------------------------------------------------------
# API de más alto nivel
# ---------------------------------------------------------------------------
def aceleraciones_cuda(tree, theta, eps, sincronizar=True):
    """Aceleraciones de todos los cuerpos con fuerzas calculadas en GPU."""
    if not CUDA_DISPONIBLE:
        raise RuntimeError("CUDA no disponible para numba en esta máquina")
    n = len(tree.positions)
    g = ArbolGPU(tree)
    df_pos = cuda.to_device(np.ascontiguousarray(tree.positions, dtype=np.float64))
    df_mass = cuda.to_device(np.ascontiguousarray(tree.masses, dtype=np.float64))
    df_acc = _lanzar(df_pos, df_mass, n, g, theta, eps)
    if sincronizar:
        cuda.synchronize()
    return df_acc.copy_to_host()


def barnes_hut_gpu(positions, masses, theta, eps,
                   leaf_capacity=_arbol.LEAF_CAPACITY, max_depth=_arbol.MAX_DEPTH):
    """Construye el árbol en CPU, calcula fuerzas en GPU. Devuelve (acc, tree)."""
    t0 = perf_counter()
    tree = _arbol.construir(positions, masses, leaf_capacity, max_depth)
    t_build = perf_counter() - t0
    t1 = perf_counter()
    acc = aceleraciones_cuda(tree, theta, eps)
    t_force = perf_counter() - t1
    return acc, tree, t_build, t_force


def aceleraciones_cuda_eventos(tree, theta, eps):
    """Igual que `aceleraciones_cuda` pero mide el kernel con eventos CUDA."""
    n = len(tree.positions)
    g = ArbolGPU(tree)
    df_pos = cuda.to_device(np.ascontiguousarray(tree.positions, dtype=np.float64))
    df_mass = cuda.to_device(np.ascontiguousarray(tree.masses, dtype=np.float64))
    df_acc = cuda.device_array((n, 3), dtype=np.float64)
    inicio = cuda.event()
    fin = cuda.event()
    inicio.record()
    _lanzar(df_pos, df_mass, n, g, theta, eps, df_acc)
    fin.record()
    fin.synchronize()
    ms = cuda.event_elapsed_time(inicio, fin)   # milisegundos
    return df_acc.copy_to_host(), ms


def fuerzas_directas(positions, masses, eps):
    """Oráculo O(N^2) vectorizado (G=1, suavizado Plummer)."""
    p = np.asarray(positions, dtype=np.float64)
    m = np.asarray(masses, dtype=np.float64)
    n = len(p)
    acc = np.zeros_like(p)
    eps2 = eps * eps
    for i in range(n):
        d = p - p[i]
        r2 = np.einsum("ij,ij->i", d, d) + eps2
        r2[i] = np.inf
        inv = m / (r2 * np.sqrt(r2))
        acc[i] = np.einsum("ij,i->j", d, inv)
    return acc


def error_relativo(a, b):
    num = np.linalg.norm(a - b)
    den = np.linalg.norm(b)
    return float(num / den) if den > 0 else float(num)


def energia_total(positions, velocities, masses, eps):
    """E = K + U con U suavizada por epsilon (G=1), idéntica a B04/B05."""
    p = np.asarray(positions, dtype=np.float64)
    v = np.asarray(velocities, dtype=np.float64)
    m = np.asarray(masses, dtype=np.float64)
    ke = 0.5 * np.sum(m * np.einsum("ij,ij->i", v, v))
    eps2 = eps * eps
    pe = 0.0
    for i in range(len(p) - 1):
        d = p[i + 1:] - p[i]
        r = np.sqrt(np.einsum("ij,ij->i", d, d) + eps2)
        pe -= np.sum(m[i] * m[i + 1:] / r)
    return float(ke + pe)


def simular_gpu(positions, velocities, masses, steps, dt, eps, theta,
                leaf_capacity=_arbol.LEAF_CAPACITY, max_depth=_arbol.MAX_DEPTH):
    """Leapfrog kick-drift-kick con fuerzas en GPU. Devuelve (pos, vel, tiempos)."""
    positions = np.asarray(positions, dtype=np.float64).copy()
    velocities = np.asarray(velocities, dtype=np.float64).copy()
    masses = np.asarray(masses, dtype=np.float64)
    n = len(positions)
    t_build = t_force = 0.0
    wall0 = perf_counter()
    acc, tree, tb, tf = barnes_hut_gpu(positions, masses, theta, eps, leaf_capacity, max_depth)
    t_build += tb
    t_force += tf
    for _ in range(steps):
        half_v = velocities + 0.5 * dt * acc
        positions += dt * half_v
        acc, tree, tb, tf = barnes_hut_gpu(positions, masses, theta, eps, leaf_capacity, max_depth)
        t_build += tb
        t_force += tf
        velocities = half_v + 0.5 * dt * acc
    wall = perf_counter() - wall0
    timings = {
        "tree_build_seconds": t_build,
        "force_seconds": t_force,
        "wall_seconds": wall,
        "integration_seconds": max(0.0, wall - t_build - t_force),
    }
    return positions, velocities, timings


def info_gpu():
    """(nombre, compute_capability) del dispositivo o None."""
    if not CUDA_DISPONIBLE:
        return None
    dev = cuda.get_current_device()
    return dev.name.decode() if isinstance(dev.name, bytes) else str(dev.name), dev.compute_capability


if __name__ == "__main__":
    print("CUDA disponible:", CUDA_DISPONIBLE)
    print("info GPU:", info_gpu() if CUDA_DISPONIBLE else "N/D")
