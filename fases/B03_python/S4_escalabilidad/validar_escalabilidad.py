"""B03-S4: validación vs oráculo y escalabilidad de N=20k a 200k.

Parte 1: valida fuerzas vs oráculo O(N²) con theta=0 (error ~1e-15).
Parte 2: mide el tiempo de una evaluación de fuerzas (serial vs 4 procesos) para
         N de 20k a 80k dentro de `pruebas.sh`. Para N=200k se ejecuta aparte
         (ver README) por su duración; si no cabe, se marca NO VERIFICADO.
"""

import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FASES = ROOT.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(FASES / "B02_arquitectura"))
sys.path.insert(0, str(FASES / "B01_oraculo" / "S1_referencia"))

from comun import arbol  # noqa: E402
from nucleo.fuerzas_paralelo import MotorParalelo  # noqa: E402
from nucleo.vectorizado import aceleraciones_vectorizado  # noqa: E402
import nbody_reference as ref  # noqa: E402

CAP = 32


def escalabilidad(tamanos, procesos=4, theta=0.5, epsilon=0.02, semilla=2):
    rng = np.random.default_rng(semilla)
    filas = []
    for n in tamanos:
        pos = rng.uniform(-1, 1, (n, 3))
        mas = np.full(n, 1.0 / n)
        t0 = time.perf_counter()
        tree = arbol.construir(pos, mas, leaf_capacity=CAP)
        t_build = time.perf_counter() - t0
        t0 = time.perf_counter()
        a_ser = aceleraciones_vectorizado(tree, theta, epsilon)
        t_ser = time.perf_counter() - t0
        motor = MotorParalelo(procesos)
        try:
            t0 = time.perf_counter()
            a_par = motor.aceleraciones(tree, theta, epsilon, particion="estatica")
            t_par = time.perf_counter() - t0
        finally:
            motor.cerrar()
        err = np.linalg.norm(a_par - a_ser) / np.linalg.norm(a_ser)
        filas.append({
            "n": n, "nodos": tree.num_nodos, "build": t_build,
            "serial": t_ser, "paralelo": t_par,
            "speedup": t_ser / t_par if t_par else 0.0, "err": err,
        })
    return filas


def main():
    print("== validación vs oráculo O(N²) (theta=0) ==")
    for n in (200, 500, 1000):
        rng = np.random.default_rng(n)
        pos = rng.uniform(-1, 1, (n, 3))
        mas = np.full(n, 1.0 / n)
        tree = arbol.construir(pos, mas, leaf_capacity=CAP)
        a_par = aceleraciones_paralelas(tree, 0.0, 0.02, 4)
        a_ref = ref.accelerations(pos, mas, 0.02)
        err = np.linalg.norm(a_par - a_ref) / np.linalg.norm(a_ref)
        print(f"  n={n:5d}  error_rel_fuerza = {err:.3e}")
        assert err < 1e-9

    print("== escalabilidad: fuerzas serial vs 4 procesos (theta=0.5) ==")
    print(f"  {'N':>7} {'nodos':>7} {'build(s)':>9} {'serial(s)':>10} "
          f"{'paralelo(s)':>11} {'speedup':>8} {'err':>8}")
    filas = escalabilidad([20000, 40000, 80000], procesos=4)
    for r in filas:
        print(f"  {r['n']:>7} {r['nodos']:>7} {r['build']:>9.2f} {r['serial']:>10.2f} "
              f"{r['paralelo']:>11.2f} {r['speedup']:>7.2f}x {r['err']:>8.0e}")
    assert all(r["err"] < 1e-12 for r in filas)
    print("PASS: B03-S4 validacion y escalabilidad verificadas (20k-80k)")


def aceleraciones_paralelas(tree, theta, epsilon, procesos):
    motor = MotorParalelo(procesos)
    try:
        return motor.aceleraciones(tree, theta, epsilon, particion="estatica")
    finally:
        motor.cerrar()


if __name__ == "__main__":
    import multiprocessing as mp

    mp.freeze_support()
    main()
