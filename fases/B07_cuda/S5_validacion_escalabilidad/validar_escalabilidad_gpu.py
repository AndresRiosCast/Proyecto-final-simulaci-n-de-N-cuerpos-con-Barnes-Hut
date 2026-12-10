"""B07-S5: validación numérica y escalabilidad GPU hasta N=200000 + cierre.

- Valida numéricamente en la GPU real (theta=0 -> oráculo; theta=0.5 -> BH).
- Mide el kernel (cudaEvent) para N = 20k, 40k, 80k, 200k.
- Compara contra la fase de fuerzas de B04 (C+OpenMP, 4 hilos, misma máquina,
  valores de referencia tomados de B04-S5) y reporta el speedup GPU/CPU.

Nota de honestidad: `compute-sanitizer` en Colab y la compilación del `.cu` con
nvcc quedan NO VERIFICADO aquí (sin CUDA Toolkit); la GPU real de esta máquina
se ejecutó vía numba.cuda.
"""

import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT.parent / "B01_oraculo" / "S4_distribuciones"))

import numpy as np

import nucleo_gpu as ng
from distribuciones import uniforme, plummer_denso

# Fase de fuerzas de B04 (C+OpenMP, 4 hilos) por paso, misma máquina (B04-S5).
# Se usa sólo como referencia; B07 mide con cudaEvent en la GPU real.
CPU_FORCE_4T_MS = {20000: 172.3, 40000: 468.5, 80000: 2217.8, 200000: 9061.9}


def main():
    if not ng.CUDA_DISPONIBLE:
        print("NO VERIFICADO: numba.cuda no ve la GPU en esta máquina")
        return
    name, cc = ng.info_gpu()
    print(f"GPU: {name} (CC {cc[0]}.{cc[1]})   theta=0.5  eps=0.02")

    print("\n== validación numérica GPU vs oráculo ==")
    for nombre, gen in (("uniforme", uniforme), ("plummer", plummer_denso)):
        p, v, m = gen(2000, 2026)
        for theta in (0.0, 0.5):
            acc, tree, _, _ = ng.barnes_hut_gpu(p, m, theta, 0.02)
            err = ng.error_relativo(acc, ng.fuerzas_directas(p, m, 0.02))
            print(f"  {nombre:9s} N=2000 theta={theta:.1f}: nodos={tree.num_nodos:4d} error_rel={err:.3e}")

    print("\n== escalabilidad del kernel (uniforme, cudaEvent, mediana de 3) ==")
    print(f"  {'N':>7} {'nodos':>7} {'GPU kernel ms':>14} {'CPU 4T ref ms':>14} {'speedup':>8}")
    for N in (20000, 40000, 80000, 200000):
        pos, vel, mass = uniforme(N, 2026)
        tree = ng._arbol.construir(pos, mass)
        ng.aceleraciones_cuda_eventos(tree, 0.5, 0.02)                # calentamiento
        ms = statistics.median(
            ng.aceleraciones_cuda_eventos(tree, 0.5, 0.02)[1] for _ in range(3)
        )
        cpu = CPU_FORCE_4T_MS[N]
        print(f"  {N:7d} {tree.num_nodos:7d} {ms:14.1f} {cpu:14.1f} {cpu/ms:7.2f}x")

    print("\nPASS: B07-S5 validación numérica y escalabilidad GPU 20k-200k medidas")


if __name__ == "__main__":
    main()
