"""B03-S3: recorrido paralelo + integración leapfrog con tiempos por fase.

Comprueba:
1. La integración leapfrog con fuerzas paralelas produce el **mismo resultado**
   con 1 o 4 procesos (cada cuerpo lo resuelve una única worker con la misma
   rutina vectorizada -> resultados idénticos bit a bit).
2. Con theta=0 y N pequeño, las posiciones tras varios pasos coinciden con el
   oráculo O(N²) (error ~1e-15).
3. Se reportan tiempos por fase (construcción de árbol, fuerzas, integración).
"""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FASES = ROOT.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(FASES / "B02_arquitectura"))
sys.path.insert(0, str(FASES / "B01_oraculo" / "S1_referencia"))

from nucleo.fuerzas_paralelo import MotorParalelo  # noqa: E402
from nucleo.integracion_paralela import simular_paralelo  # noqa: E402
import nbody_reference as ref  # noqa: E402


def integrar(procesos, pos, vel, mas, steps, dt, eps, theta, cap=32, particion="estatica"):
    motor = MotorParalelo(procesos)
    try:
        return simular_paralelo(pos, vel, mas, steps, dt, eps, theta, motor,
                                particion=particion, leaf_capacity=cap)
    finally:
        motor.cerrar()


def main():
    rng = np.random.default_rng(3)
    n = 2000
    pos = rng.uniform(-1, 1, (n, 3))
    vel = rng.normal(0, 0.01, (n, 3))
    mas = np.full(n, 1.0 / n)
    steps, dt, eps, theta = 10, 0.005, 0.02, 0.5

    print("== 1) 1 proceso vs 4 procesos (misma semilla) ==")
    p1, v1, _ = integrar(1, pos, vel, mas, steps, dt, eps, theta)
    p4, v4, _ = integrar(4, pos, vel, mas, steps, dt, eps, theta)
    err_p = np.linalg.norm(p4 - p1) / np.linalg.norm(p1)
    err_v = np.linalg.norm(v4 - v1) / np.linalg.norm(v1)
    print(f"  error posiciones = {err_p:.3e}   error velocidades = {err_v:.3e}")
    assert err_p < 1e-12 and err_v < 1e-12

    print("== 2) vs oráculo O(N²) (theta=0, N=200, 5 pasos) ==")
    n2 = 200
    pos2 = rng.uniform(-0.8, 0.8, (n2, 3))
    vel2 = rng.normal(0, 0.005, (n2, 3))
    mas2 = np.full(n2, 1.0 / n2)
    pp, vp, _ = integrar(4, pos2, vel2, mas2, 5, 1e-3, 0.01, 0.0)
    po, vo = pos2.copy(), vel2.copy()
    for _ in range(5):
        po, vo = ref.leapfrog_step(po, vo, mas2, 1e-3, 0.01)
    err_o = np.linalg.norm(pp - po) / np.linalg.norm(po)
    print(f"  error vs oráculo (theta=0) = {err_o:.3e}")
    assert err_o < 1e-9

    print("== 3) tiempos por fase (N=20000, 5 pasos, 4 procesos) ==")
    n3 = 20000
    pos3 = rng.uniform(-1, 1, (n3, 3))
    vel3 = rng.normal(0, 0.01, (n3, 3))
    mas3 = np.full(n3, 1.0 / n3)
    _, _, t = integrar(4, pos3, vel3, mas3, 5, 0.005, 0.02, 0.5)
    print(f"  tree_build = {t['tree_seconds']:.3f}s")
    print(f"  force      = {t['force_seconds']:.3f}s  (paralelo)")
    print(f"  integration= {t['integration_seconds']:.3f}s")
    print(f"  wall       = {t['wall_seconds']:.3f}s")
    reparto = 100.0 * t['force_seconds'] / t['wall_seconds']
    print(f"  fraccion de pared en fuerzas = {reparto:.1f}%")
    print("PASS: B03-S3 recorrido paralelo e integracion verificados")


if __name__ == "__main__":
    import multiprocessing as mp

    mp.freeze_support()
    main()
