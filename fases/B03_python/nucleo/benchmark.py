"""Banco de pruebas de rendimiento y validación para la versión Python (B03).

Mide, para distintos N y número de procesos:
- tiempo de construcción del árbol (serial),
- tiempo de fuerzas secuencial (vectorizado) vs paralelo,
- speedup y eficiencia,
- error relativo frente a la referencia (direcciones de fuerza normalizadas).

Todas las cifras que se documentan en los informes salen de ejecutar este
script en la máquina local (4 núcleos físicos / 8 lógicos).
"""

import time

import numpy as np

from . import memoria_compartida  # noqa: F401
from .fuerzas_paralelo import MotorParalelo
from .integracion_paralela import simular_paralelo
from .vectorizado import aceleraciones_vectorizado


def _importar_arbol():
    import sys
    from pathlib import Path

    fases = Path(__file__).resolve().parents[2]
    ruta = str(fases / "B02_arquitectura")
    if ruta not in sys.path:
        sys.path.insert(0, ruta)
    from comun import arbol as _arbol

    return _arbol


def _importar_oraculo():
    import sys
    from pathlib import Path

    fases = Path(__file__).resolve().parents[2]
    ruta = str(fases / "B01_oraculo" / "S1_referencia")
    if ruta not in sys.path:
        sys.path.insert(0, ruta)
    import nbody_reference as ref

    return ref


def error_relativo(a, b):
    den = np.linalg.norm(b)
    return float(np.linalg.norm(a - b) / den) if den else 0.0


def bench_fuerzas(n, procesos, theta=0.5, epsilon=0.02, semilla=0, leaf_capacity=32):
    """Compara fuerza secuencial vs paralela (estática y dinámica) para un N."""
    arbol = _importar_arbol()
    rng = np.random.default_rng(semilla)
    pos = rng.uniform(-1, 1, (n, 3))
    mas = np.full(n, 1.0 / n)

    t0 = time.perf_counter()
    tree = arbol.construir(pos, mas, leaf_capacity=leaf_capacity)
    t_build = time.perf_counter() - t0

    t0 = time.perf_counter()
    a_ser = aceleraciones_vectorizado(tree, theta, epsilon)
    t_ser = time.perf_counter() - t0

    motor = MotorParalelo(procesos)
    try:
        t0 = time.perf_counter()
        a_est = motor.aceleraciones(tree, theta, epsilon, particion="estatica")
        t_est = time.perf_counter() - t0
        t0 = time.perf_counter()
        a_din = motor.aceleraciones(tree, theta, epsilon, particion="dinamica")
        t_din = time.perf_counter() - t0
    finally:
        motor.cerrar()

    return {
        "n": n,
        "procesos": procesos,
        "nodos": tree.num_nodos,
        "leaf_capacity": leaf_capacity,
        "t_build_s": t_build,
        "t_serial_s": t_ser,
        "t_estatica_s": t_est,
        "t_dinamica_s": t_din,
        "speedup_estatica": t_ser / t_est if t_est else 0.0,
        "speedup_dinamica": t_ser / t_din if t_din else 0.0,
        "err_estatica": error_relativo(a_est, a_ser),
        "err_dinamica": error_relativo(a_din, a_ser),
    }


def validar_vs_oraculo(n, procesos, theta=0.0, epsilon=0.02, semilla=0):
    """Con theta=0 y N pequeño, la fuerza debe coincidir con el oráculo O(N²)."""
    arbol = _importar_arbol()
    ref = _importar_oraculo()
    rng = np.random.default_rng(semilla)
    pos = rng.uniform(-1, 1, (n, 3))
    mas = np.full(n, 1.0 / n)
    tree = arbol.construir(pos, mas)
    a_par = aceleraciones_paralelas_simple(tree, theta, epsilon, procesos)
    a_ref = ref.accelerations(pos, mas, epsilon)
    return error_relativo(a_par, a_ref)


def aceleraciones_paralelas_simple(tree, theta, epsilon, procesos):
    motor = MotorParalelo(procesos)
    try:
        return motor.aceleraciones(tree, theta, epsilon, particion="estatica")
    finally:
        motor.cerrar()


def bench_integracion(n, procesos, steps, dt, theta=0.5, epsilon=0.02, semilla=0):
    """Tiempos por fase de una simulación leapfrog paralela."""
    rng = np.random.default_rng(semilla)
    pos = rng.uniform(-1, 1, (n, 3))
    vel = rng.normal(0, 0.005, (n, 3))
    mas = np.full(n, 1.0 / n)
    motor = MotorParalelo(procesos)
    try:
        _, _, t = simular_paralelo(pos, vel, mas, steps, dt, epsilon, theta, motor,
                                   particion="dinamica")
    finally:
        motor.cerrar()
    return t


def _main():
    import multiprocessing as mp

    mp.freeze_support()
    print("== validación vs oráculo O(N²) (theta=0) ==")
    for n in (100, 300, 600):
        err = validar_vs_oraculo(n, procesos=4, theta=0.0)
        print(f"  n={n:5d}  error_rel_fuerza={err:.3e}")

    print("== rendimiento de fuerzas (theta=0.5) ==")
    for n in (5000, 10000, 20000):
        r = bench_fuerzas(n, procesos=4)
        print(
            f"  n={r['n']:6d} nodos={r['nodos']:6d} "
            f"serial={r['t_serial_s']:.3f}s est={r['t_estatica_s']:.3f}s "
            f"din={r['t_dinamica_s']:.3f}s "
            f"speedup_est={r['speedup_estatica']:.2f}x "
            f"err_est={r['err_estatica']:.2e}"
        )


if __name__ == "__main__":
    _main()
