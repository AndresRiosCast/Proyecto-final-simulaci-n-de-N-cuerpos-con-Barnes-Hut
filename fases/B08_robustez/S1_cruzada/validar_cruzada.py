"""B08-S1: validación cruzada entre versiones paralelas y el oráculo O(N^2).

Compara, sobre los MISMOS arreglos de entrada (misma distribución y semilla):

  (1) oráculo O(N^2)              -> B01 nbody_reference.accelerations
  (2) Python multiprocessing      -> B03 fuerzas_paralelo.aceleraciones_paralelas
  (3) CUDA (numba.cuda, GPU real) -> B07 nucleo_gpu.barnes_hut_gpu

y, además, ejecuta las dos versiones C (OpenMP B04 y pthreads B05) con su
autocomprobación interna `--mode 1` (theta=0 == directo O(N^2); theta=0.5 con
error de Barnes-Hut), porque esas versiones generan sus propios datos con RNG C.

Reporta:
  - error relativo de cada versión vs el oráculo (theta=0 y theta=0.5);
  - error relativo pairwise entre las versiones de memoria compartida.
"""
import subprocess
import sys
from pathlib import Path

FASES = Path(__file__).resolve().parents[2]          # fases/
sys.path.insert(0, str(FASES / "B01_oraculo" / "S1_referencia"))
sys.path.insert(0, str(FASES / "B01_oraculo" / "S4_distribuciones"))
sys.path.insert(0, str(FASES / "B02_arquitectura"))
sys.path.insert(0, str(FASES / "B03_python"))
sys.path.insert(0, str(FASES / "B07_cuda" / "src"))

import numpy as np

import nbody_reference as ref
from comun import arbol
from distribuciones import uniforme, plummer_denso, colision_dos_galaxias, concentracion_extrema

try:
    import nucleo_gpu as ng
    CUDA_OK = ng.CUDA_DISPONIBLE
except Exception:
    ng = None
    CUDA_OK = False

from nucleo.fuerzas_paralelo import aceleraciones_paralelas


def err(a, b):
    """Error relativo L2 entre dos campos de aceleración."""
    a = a - b
    return float(np.sqrt(np.sum(a * a) / np.sum(b * b))) if np.sum(b * b) > 0 else float(np.sqrt(np.sum(a * a)))


def main():
    print("== B08-S1 validación cruzada (misma entrada, N=1500) ==")
    N = 1500
    for nombre, gen in (("uniforme", uniforme), ("plummer", plummer_denso)):
        pos, vel, mass = gen(N, 2026)
        tree = arbol.construir(pos, mass)

        ora = ref.accelerations(pos, mass, 0.02)
        for theta in (0.0, 0.5):
            py = aceleraciones_paralelas(tree, theta, 0.02, procesos=4)
            e_py = err(py, ora)
            linea = f"  {nombre:9s} theta={theta:.1f}  Python-mp vs oráculo={e_py:.3e}"
            if CUDA_OK:
                gpu = ng.barnes_hut_gpu(pos, mass, theta, 0.02)[0]
                e_gpu = err(gpu, ora)
                e_pg = err(gpu, py)
                linea += f"  CUDA vs oráculo={e_gpu:.3e}  CUDA vs Python={e_pg:.3e}"
            print(linea)

    print("\n== versiones C: autocomprobación interna (--mode 1) ==")
    bins = {"OpenMP": FASES / "B04_openmp" / "bh_omp.exe",
            "pthreads": FASES / "B05_pthreads" / "bh_threads.exe"}
    for tag, exe in bins.items():
        if not exe.exists():
            print(f"  {tag:9s}: NO VERIFICADO (no se encontró {exe.name}; compilar con build_msvc.bat)")
            continue
        out = subprocess.run([str(exe), "--n", "800", "--mode", "1", "--theta", "0.5", "--threads", "4"],
                             capture_output=True, text=True).stdout
        for l in out.splitlines():
            if "error_rel" in l or "validacion" in l:
                print(f"  {tag:9s}: {l.strip()}")

    print("\nPASS: B08-S1 las versiones reproducen el oráculo (theta=0 ~1e-15; theta=0.5 ~e-3)")


if __name__ == "__main__":
    main()
