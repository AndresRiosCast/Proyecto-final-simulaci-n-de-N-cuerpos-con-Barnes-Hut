"""Comprobación bajo el simulador de CUDA de numba (NUMBA_ENABLE_CUDASIM=1).

El simulador ejecuta el kernel en CPU con **comprobación de límites** de los
arreglos del device y de la pila local; cualquier acceso fuera de rango o race
lógica lanzaría una excepción de Python. Sirve como sustituto local de
`compute-sanitizer` (que requiere el CUDA Toolkit, no instalado aquí).

Se invoca como subproceso con NUMBA_ENABLE_CUDASIM=1 desde validar_sanitizer.py.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT.parent / "B01_oraculo" / "S4_distribuciones"))

import numpy as np

import nucleo_gpu as ng
from distribuciones import plummer_denso


def main():
    print("(CUDASIM) simulación por CPU con comprobación de límites")
    pos, vel, mass = plummer_denso(300, 7)
    tree = ng._arbol.construir(pos, mass)
    acc = ng.aceleraciones_cuda(tree, 0.5, 0.02)
    ref = ng.fuerzas_directas(pos, mass, 0.02)
    print(f"(CUDASIM) N=300 error_rel={ng.error_relativo(acc, ref):.3e}")

    casos = {
        "N=1": np.array([[0.0, 0.0, 0.0]]),
        "coincidentes": np.zeros((60, 3)),
        "dos_puntos_x100": np.array([[0., 0., 0.], [1., 1., 1.]] * 100),
    }
    for tag, p in casos.items():
        mm = np.full(len(p), 1.0 / len(p))
        tr = ng._arbol.construir(p, mm)
        a = ng.aceleraciones_cuda(tr, 0.5, 0.02)
        assert np.all(np.isfinite(a)), tag
        print(f"(CUDASIM) {tag}: OK nodos={tr.num_nodos}")
    print("(CUDASIM) PASS: sin accesos fuera de rango ni divergencias ilegales")


if __name__ == "__main__":
    main()
