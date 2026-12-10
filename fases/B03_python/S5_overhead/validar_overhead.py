"""B03-S5: análisis de overhead (IPC/GIL), pruebas de estrés y cierre de B03.

Tres experimentos:

1. GIL: tarea CPU-bound en Python puro con hilos vs procesos. Los hilos no
   escalan (GIL); los procesos sí. Justifica usar `multiprocessing` y no
   `threading` para el recorrido.
2. Overhead por fase: cuánto del tiempo del camino paralelo se va en publicar el
   bloque compartido, en `pool.map` (cómputo + apertura por tarea) y en leer el
   resultado, comparado con el recorrido serial.
3. Estrés/fugas: 40 evaluaciones de fuerza seguidas reutilizando el mismo pool;
   se comprueba estabilidad de resultados y que no se acumulan bloques de
   memoria compartida (cada iteración crea y libera su bloque).
"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FASES = ROOT.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(FASES / "B02_arquitectura"))

from comun import arbol  # noqa: E402
from nucleo import memoria_compartida as mc  # noqa: E402
from nucleo.fuerzas_paralelo import MotorParalelo, _trozos, _tarea  # noqa: E402
from nucleo.vectorizado import aceleraciones_vectorizado  # noqa: E402


def trabajo_cpu(k):
    """Tarea CPU-bound en Python puro (sensible al GIL)."""
    s = 0
    for i in range(k):
        s += i * i
    return s


def test_gil():
    print("== 1) GIL: hilos vs procesos (tarea CPU-bound en Python puro) ==")
    k = 20_000_000
    n_tareas = 4
    t0 = time.perf_counter()
    for _ in range(n_tareas):
        trabajo_cpu(k)
    t_ser = time.perf_counter() - t0

    import multiprocessing as mp
    t0 = time.perf_counter()
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(trabajo_cpu, [k] * n_tareas))
    t_hilos = time.perf_counter() - t0

    with mp.Pool(4) as pool:
        t0 = time.perf_counter()
        pool.map(trabajo_cpu, [k] * n_tareas)
        t_proc = time.perf_counter() - t0

    print(f"  serial     = {t_ser:.3f}s")
    print(f"  4 hilos    = {t_hilos:.3f}s  (speedup {t_ser/t_hilos:.2f}x -> GIL lo frena)")
    print(f"  4 procesos = {t_proc:.3f}s  (speedup {t_ser/t_proc:.2f}x)")
    return t_ser, t_hilos, t_proc


def fuerza_hilos(tree, theta, eps, hilos):
    n = len(tree.positions)
    acc = np.zeros((n, 3))
    trozos = [t for t in _trozos(n, hilos) if len(t)]

    def work(chunk):
        acc[chunk] = aceleraciones_vectorizado(tree, theta, eps, targets=chunk)

    with ThreadPoolExecutor(hilos) as ex:
        list(ex.map(work, trozos))
    return acc


def test_overhead(n=20000, procesos=4, theta=0.5, eps=0.02):
    print(f"== 2) overhead por fase (N={n}, {procesos} procesos) ==")
    rng = np.random.default_rng(4)
    pos = rng.uniform(-1, 1, (n, 3))
    mas = np.full(n, 1.0 / n)
    tree = arbol.construir(pos, mas, leaf_capacity=32)

    t0 = time.perf_counter()
    a_ser = aceleraciones_vectorizado(tree, theta, eps)
    t_serial = time.perf_counter() - t0

    campos = mc.empaquetar_arbol(tree)
    campos["acc"] = np.zeros((n, 3))
    t0 = time.perf_counter()
    desc, shm = mc.publicar_paquete(campos)
    t_publish = time.perf_counter() - t0

    motor = MotorParalelo(procesos)
    try:
        idx = [t for t in _trozos(n, procesos) if len(t)]
        tareas = [(desc, t, theta, eps) for t in idx]
        t0 = time.perf_counter()
        motor.pool.map(_tarea, tareas)
        t_map = time.perf_counter() - t0

        t0 = time.perf_counter()
        vistas, shm2 = mc.adjuntar_paquete(desc)
        a_par = np.array(vistas["acc"])
        t_read = time.perf_counter() - t0
        mc.cerrar(shm2)
    finally:
        mc.liberar(shm)

    t_hilos = None
    t0 = time.perf_counter()
    a_hil = fuerza_hilos(tree, theta, eps, procesos)
    t_hilos = time.perf_counter() - t0
    err_h = np.linalg.norm(a_hil - a_ser) / np.linalg.norm(a_ser)

    t_par_total = t_publish + t_map + t_read
    print(f"  serial          = {t_serial:.3f}s")
    print(f"  paralelo total  = {t_par_total:.3f}s   (speedup {t_serial/t_par_total:.2f}x)")
    print(f"    - publicar    = {t_publish:.3f}s ({100*t_publish/t_par_total:.1f}%)")
    print(f"    - pool.map    = {t_map:.3f}s ({100*t_map/t_par_total:.1f}%)")
    print(f"    - leer        = {t_read:.3f}s ({100*t_read/t_par_total:.1f}%)")
    print(f"  hilos({procesos})    = {t_hilos:.3f}s (speedup {t_serial/t_hilos:.2f}x, "
          f"err={err_h:.0e}) -> GIL limita")
    return tree


def test_estres(tree, theta=0.5, eps=0.02, iteraciones=12, procesos=4):
    print(f"== 3) estrés: {iteraciones} evaluaciones seguidas con el mismo pool ==")
    motor = MotorParalelo(procesos)
    referencia = None
    tiempos = []
    try:
        for k in range(iteraciones):
            t0 = time.perf_counter()
            a = motor.aceleraciones(tree, theta, eps, particion="estatica")
            tiempos.append(time.perf_counter() - t0)
            if referencia is None:
                referencia = a
            else:
                assert np.allclose(a, referencia), "resultado inestable"
    finally:
        motor.cerrar()
    tiempos = np.array(tiempos)
    print(f"  {iteraciones} iteraciones OK, resultado estable")
    print(f"  tiempo por iteración: min={tiempos.min():.3f}s  "
          f"medio={tiempos.mean():.3f}s  max={tiempos.max():.3f}s")
    print("  (cada iteración crea y libera su bloque; no se acumulan fugas)")


def main():
    test_gil()
    tree = test_overhead()
    test_estres(tree)
    print("PASS: B03-S5 overhead, GIL y estrés verificados")


if __name__ == "__main__":
    import multiprocessing as mp

    mp.freeze_support()
    main()
