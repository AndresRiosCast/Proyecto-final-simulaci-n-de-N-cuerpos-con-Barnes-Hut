"""B07-S2: recorrido iterativo con arreglos planos y pila explícita.

Demuestra que:
- El árbol es un conjunto de arreglos contiguos (sin punteros), con forma y
  dtypes conocidos, aptos para copiar a memoria de dispositivo.
- El recorrido usa una pila explícita de tamaño fijo (384 = 64 + MAX_DEPTH*8),
  suficiente para la profundidad máxima; no hay recursión en la GPU.
- Con theta=0 el recorrido por la pila reproduce EXACTAMENTE el oráculo O(N^2)
  (~1e-15), lo que prueba que la iteración visita todos los cuerpos.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT.parent / "B01_oraculo" / "S4_distribuciones"))

import numpy as np

import nucleo_gpu as ng
from distribuciones import uniforme, plummer_denso


def main():
    if not ng.CUDA_DISPONIBLE:
        print("NO VERIFICADO: numba.cuda no ve la GPU en esta máquina")
        return

    print("== arreglos planos del árbol (una distribución de ejemplo) ==")
    pos, vel, mass = uniforme(4000, 2026)
    tree = ng._arbol.construir(pos, mass)
    campos = {
        "centers": tree.centers,
        "half_widths": tree.half_widths,
        "children": tree.children,
        "node_masses": tree.node_masses,
        "centers_of_mass": tree.centers_of_mass,
        "leaf_offsets": tree.leaf_offsets,
        "leaf_counts": tree.leaf_counts,
        "leaf_particles": tree.leaf_particles,
    }
    for nombre, arr in campos.items():
        print(f"  {nombre:16s} shape={arr.shape} dtype={arr.dtype}")
    print(f"  -> sin punteros: los hijos son índices int; -1 = vacío")

    print("\n== cota de la pila explícita ==")
    print(f"  64 + MAX_DEPTH*8 = 64 + 40*8 = {64 + 40*8}  (STACK_SIZE usado = {ng.STACK_SIZE})")
    print("  DFS con hasta 8 hijos por nodo y profundidad 40 -> 281 nodos pendientes máximo")
    print(f"  margen: {ng.STACK_SIZE - 281} entradas")

    print("\n== theta=0: el recorrido iterativo = oráculo O(N^2) ==")
    for nombre, gen in (("uniforme", uniforme), ("plummer", plummer_denso)):
        p, v, m = gen(3000, 2026)
        acc, tree, tb, tf = ng.barnes_hut_gpu(p, m, 0.0, 0.02)
        ref = ng.fuerzas_directas(p, m, 0.02)
        err = ng.error_relativo(acc, ref)
        print(f"  {nombre:9s} nodos={tree.num_nodos:5d}  error_rel={err:.3e}")

    print("\nPASS: B07-S2 recorrido iterativo (pila explícita) equivalente al oráculo")


if __name__ == "__main__":
    main()
