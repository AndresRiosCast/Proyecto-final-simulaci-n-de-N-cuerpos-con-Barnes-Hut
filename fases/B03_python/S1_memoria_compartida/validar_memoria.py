"""B03-S1: arreglos en memoria compartida y evitación de copias.

Comprueba:
1. Ida y vuelta publicar -> adjuntar mantiene los valores exactos.
2. La vista del worker es **zero-copy** (misma dirección de memoria que el bloque).
3. Lo que cruza la frontera de proceso (el descriptor) es minúsculo comparado
   con los datos (no se copia el octree entero).
4. Las fuerzas paralelas coinciden exactamente con el recorrido vectorizado
   secuencial (error 0 al usar los mismos datos).
"""

import pickle
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]          # fases/B03_python
FASES = ROOT.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(FASES / "B02_arquitectura"))

from nucleo import memoria_compartida as mc          # noqa: E402
from nucleo.fuerzas_paralelo import MotorParalelo     # noqa: E402
from nucleo.vectorizado import aceleraciones_vectorizado  # noqa: E402
from comun import arbol                               # noqa: E402


def main():
    print("== 1) ida y vuelta en memoria compartida ==")
    origen = {
        "posiciones": np.arange(24, dtype=np.float64).reshape(8, 3),
        "masas": np.linspace(0.1, 0.8, 8),
    }
    desc, bloques = mc.publicar(origen)
    vistas, _ = mc.adjuntar(desc)
    for k in origen:
        assert np.array_equal(vistas[k], origen[k]), k
    print(f"  OK: {len(origen)} arreglos reconstruidos sin pérdida")

    print("== 2) memoria realmente compartida (no copia) ==")
    # Si es memoria compartida, un cambio escrito por una vista se ve al
    # volver a adjuntar el bloque (una copia NO propagaría el cambio).
    vistas["posiciones"][0, 0] = 12345.0
    vistas2, _ = mc.adjuntar(desc)
    propagado = vistas2["posiciones"][0, 0] == 12345.0
    print(f"  cambio visible tras re-adjuntar: {propagado}")
    assert propagado, "el dato no está compartido: parece una copia"
    print("  OK: el mismo buffer se comparte entre procesos (zero-copy)")
    mc.cerrar(_)
    mc.liberar(bloques)

    print("== 3) coste de la frontera de proceso (descriptor) ==")
    rng = np.random.default_rng(1)
    n = 20000
    pos = rng.uniform(-1, 1, (n, 3))
    mas = np.full(n, 1.0 / n)
    tree = arbol.construir(pos, mas)
    desc_arbol, bloques_arbol = mc.publicar(mc.empaquetar_arbol(tree))
    bytes_datos = sum(b.size for b in bloques_arbol.values())
    bytes_desc = len(pickle.dumps(desc_arbol))
    print(f"  datos del octree = {bytes_datos:>10,d} bytes")
    print(f"  descriptor pickle= {bytes_desc:>10,d} bytes  "
          f"({100.0*bytes_desc/bytes_datos:.2f}% del total)")
    print(f"  copia evitada    = {bytes_datos - bytes_desc:>10,d} bytes por paso")
    mc.liberar(bloques_arbol)

    print("== 4) equivalencia paralelo vs secuencial ==")
    tree = arbol.construir(pos, mas)
    a_ser = aceleraciones_vectorizado(tree, 0.5, 0.02)
    motor = MotorParalelo(procesos=4)
    try:
        a_par = motor.aceleraciones(tree, 0.5, 0.02, particion="estatica")
    finally:
        motor.cerrar()
    err = np.linalg.norm(a_par - a_ser) / np.linalg.norm(a_ser)
    print(f"  error_rel = {err:.3e}")
    assert err < 1e-12
    print("PASS: B03-S1 memoria compartida y zero-copy verificados")


if __name__ == "__main__":
    import multiprocessing as mp

    mp.freeze_support()
    main()
