"""B07-S4: auditoría de memoria y carreras en la versión CUDA.

`compute-sanitizer` (memcheck / racecheck) requiere el CUDA Toolkit, que NO está
instalado en esta máquina Windows -> se marca **NO VERIFICADO** y se deja el
comando exacto para Colab.

Como sustituto local se ejecuta:
  1. el kernel en la GPU real sobre casos borde (N=1, cuerpos coincidentes,
     duplicados) comprobando resultados finitos; y
  2. el kernel bajo el **simulador de numba** (NUMBA_ENABLE_CUDASIM=1), que
     comprueba límites de arreglos y de la pila local -> detecta accesos fuera
     de rango que compute-sanitizer marcaría como memcheck.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT.parent / "B01_oraculo" / "S4_distribuciones"))

import numpy as np

import nucleo_gpu as ng


def main():
    if not ng.CUDA_DISPONIBLE:
        print("NO VERIFICADO: numba.cuda no ve la GPU en esta máquina")
        return

    print("== compute-sanitizer ==")
    cs = shutil.which("compute-sanitizer") or shutil.which("compute-sanitizer.exe")
    if cs:
        print(f"  encontrado en {cs}: (ejecutar sobre el binario .cu compilado en Colab)")
    else:
        print("  NO VERIFICADO: compute-sanitizer no está instalado (requiere CUDA Toolkit).")
        print("  En Colab con el .cu compilado:")
        print("    compute-sanitizer --tool memcheck  ./bh_cuda --n 2000 --mode 1")
        print("    compute-sanitizer --tool racecheck ./bh_cuda --n 2000 --mode 1")

    print("\n== casos borde en GPU real (resultado finito, sin NaNs) ==")
    casos = {
        "N=1": np.array([[0.0, 0.0, 0.0]]),
        "coincidentes(60)": np.zeros((60, 3)),
        "duplicados x100": np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]] * 100),
    }
    for tag, p in casos.items():
        mm = np.full(len(p), 1.0 / len(p))
        tr = ng._arbol.construir(p, mm)
        a = ng.aceleraciones_cuda(tr, 0.5, 0.02)
        estado = "finito" if np.all(np.isfinite(a)) else "NaN/Inf"
        print(f"  {tag:18s} nodos={tr.num_nodos:3d}  {estado}")
        assert estado == "finito", tag

    print("\n== sustituto local: kernel bajo CUDASIM (comprobación de límites) ==")
    env = dict(os.environ, NUMBA_ENABLE_CUDASIM="1")
    r = subprocess.run([sys.executable, str(Path(__file__).with_name("_cudasim_check.py"))],
                       env=env, capture_output=True, text=True)
    salida = (r.stdout + r.stderr).strip()
    for linea in salida.splitlines():
        if linea.startswith("(CUDASIM)"):
            print("  " + linea)
    if r.returncode != 0:
        print("  CUDASIM FALLÓ:")
        print(salida)
        raise SystemExit(1)

    print("\nPASS: B07-S4 casos borde OK + CUDASIM sin accesos ilegales "
          "(compute-sanitizer NO VERIFICADO: requiere toolkit/Colab)")


if __name__ == "__main__":
    main()
