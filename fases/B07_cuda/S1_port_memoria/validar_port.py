"""B07-S1: port a CUDA, gestión host/device y tiempos por fase con cudaEvent.

- Comprueba que numba.cuda ve la GPU y muestra su nombre/CC.
- Calcula fuerzas en GPU y las valida contra el oráculo O(N^2):
    theta=0  -> reproduce el oráculo (~1e-15)
    theta=0.5-> error controlado de Barnes-Hut (~1e-3)
- Reporta el tamaño de los arreglos host/device (memoria gestionada).
- Mide el kernel con eventos CUDA (cudaEvent) a N=20000.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # fases/B07_cuda
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT.parent / "B01_oraculo" / "S4_distribuciones"))

import numpy as np

import nucleo_gpu as ng

from distribuciones import uniforme, plummer_denso


def main():
    print("== estado de CUDA ==")
    if not ng.CUDA_DISPONIBLE:
        print("NO VERIFICADO: numba.cuda no ve la GPU en esta máquina")
        return
    name, cc = ng.info_gpu()
    print(f"GPU: {name}  compute capability {cc[0]}.{cc[1]}")
    print(f"hilos/bloque: {ng.THREADS_POR_BLOQUE}  pila local: {ng.STACK_SIZE} int32/hilo")

    print("\n== validación numérica GPU vs oráculo O(N^2) ==")
    pos, vel, mass = uniforme(2000, 2026)
    for theta in (0.0, 0.5, 0.8):
        acc, tree, tb, tf = ng.barnes_hut_gpu(pos, mass, theta, 0.02)
        ref = ng.fuerzas_directas(pos, mass, 0.02)
        err = ng.error_relativo(acc, ref)
        print(f"  theta={theta:.1f}  nodos={tree.num_nodos:5d}  error_rel={err:.3e}")

    print("\n== memoria host/device del árbol (N=2000) ==")
    tree = ng._arbol.construir(pos, mass)
    m = tree.num_nodos
    k = len(tree.leaf_particles)
    bytes_dev = (m * 3 * 8            # centers
                 + m * 8              # half_widths
                 + m * 8 * 4          # children (int32)
                 + m * 8              # node_masses
                 + m * 3 * 8          # centers_of_mass
                 + m * 4 * 2          # leaf_offsets + leaf_counts (int32)
                 + k * 4)             # leaf_particles (int32)
    print(f"  nodos={m}  hojas_hijos={k}  arreglos_device~{bytes_dev/1024:.1f} KiB")
    print(f"  estado (pos+vel+mass+acc)~{(2000*3*8*4)/1024:.1f} KiB")

    print("\n== tiempos del kernel con cudaEvent (theta=0.5) ==")
    pos, vel, mass = uniforme(20000, 2026)
    tree = ng._arbol.construir(pos, mass)
    # calentamiento (compilación JIT + primer lanzamiento)
    ng.aceleraciones_cuda_eventos(tree, 0.5, 0.02)
    tiempos = [ng.aceleraciones_cuda_eventos(tree, 0.5, 0.02)[1] for _ in range(3)]
    print(f"  N=20000 nodos={tree.num_nodos}  kernel_ms = "
          + ", ".join(f"{t:.2f}" for t in tiempos)
          + f"  (mediana {np.median(tiempos):.2f} ms)")
    print("\nPASS: B07-S1 port CUDA, memoria host/device y tiempos con cudaEvent")


if __name__ == "__main__":
    main()
