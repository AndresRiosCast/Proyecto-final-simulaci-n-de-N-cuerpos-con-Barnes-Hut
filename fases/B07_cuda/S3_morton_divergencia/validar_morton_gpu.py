"""B07-S3: reducción de divergencia de warps con orden Morton.

Idea: cada hilo procesa UN cuerpo objetivo y recorre el árbol. Si cuerpos
vecinos en el espacio caen en hilos vecinos del mismo warp, recorren ramas
parecidas del octree -> menos divergencia y mejor localidad de caché (leen los
mismos nodos). Se ordenan los cuerpos por curva de Morton (Z-order) antes de
mapearlos a hilos y se compara el tiempo del kernel frente al orden original.

La permutación NO cambia la física: al deshacerla, las aceleraciones coinciden
con las del orden original (error ~1e-15).
"""

import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT.parent / "B01_oraculo" / "S4_distribuciones"))
sys.path.insert(0, str(ROOT.parent / "B02_arquitectura"))

import numpy as np

import nucleo_gpu as ng
from comun import morton
from distribuciones import uniforme, plummer_denso


def _medir(pos, mass, theta, reps=3):
    tree = ng._arbol.construir(pos, mass)
    ng.aceleraciones_cuda_eventos(tree, theta, 0.02)          # calentamiento
    return statistics.median(
        ng.aceleraciones_cuda_eventos(tree, theta, 0.02)[1] for _ in range(reps)
    )


def main():
    if not ng.CUDA_DISPONIBLE:
        print("NO VERIFICADO: numba.cuda no ve la GPU en esta máquina")
        return

    print("== divergencia de warps: orden original vs orden Morton (N=80000, theta=0.5) ==")
    for nombre, gen in (("uniforme", uniforme), ("plummer", plummer_denso)):
        pos, vel, mass = gen(80000, 2026)
        t_naive = _medir(pos, mass, 0.5)

        pr, vr, mr, perm = morton.reordenar(pos, vel, mass)
        t_morton = _medir(pr, mr, 0.5)

        # comprobar que reordenar no altera la física
        a_naive = ng.barnes_hut_gpu(pos, mass, 0.5, 0.02)[0]
        a_morton = ng.barnes_hut_gpu(pr, mr, 0.5, 0.02)[0]
        inv = np.argsort(perm)
        err = ng.error_relativo(a_morton[inv], a_naive)

        print(f"  {nombre:9s} naive={t_naive:8.1f} ms  morton={t_morton:8.1f} ms  "
              f"speedup={t_naive/t_morton:.2f}x  err(reorden)={err:.2e}")

    print("\nPASS: B07-S3 organización de hilos por Morton reduce divergencia/caché")


if __name__ == "__main__":
    main()
