"""Compatibilidad CUDA para numba en esta máquina (B07).

Problema: esta máquina tiene GPU NVIDIA (GTX 1050 Ti) y driver, pero **no**
tiene el CUDA Toolkit completo (`nvcc`, `libNVVM`), así que `numba.cuda` no
puede compilar kernels por defecto ("libNVVM cannot be found").

Solución: los paquetes pip `nvidia-cuda-nvcc-cu12`, `nvidia-cuda-runtime-cu12`
y `nvidia-cuda-nvrtc-cu12` sí incluyen `nvvm*.dll`, `libdevice*.bc`,
`cudart*.dll` y `ptxas.exe`. `ensure_cuda()` ensambla un `CUDA_HOME` mínimo
(idempotente, en el directorio temporal) copiando esos archivos a la
estructura que numba espera:

    <CUDA_HOME>/nvvm/bin/nvvm*.dll
    <CUDA_HOME>/nvvm/libdevice/libdevice*.bc
    <CUDA_HOME>/bin/cudart*.dll, nvrtc*.dll, ptxas.exe

y exporta CUDA_HOME/CUDA_PATH/PATH antes de que numba localice NVVM.

Si no se encuentran esas DLLs (p. ej. en Colab con toolkit completo), no hace
nada: el toolkit del sistema ya basta. Devuelve True/False según si la GPU
queda disponible para numba.
"""

import glob
import os
import shutil
import site

_HOME_DIRNAME = "numba_cuda_home"


def _site_packages():
    paths = list(site.getsitepackages())
    try:
        user = site.getusersitepackages()
    except Exception:  # pragma: no cover
        user = None
    if user and user not in paths:
        paths.append(user)
    return paths


def _find_nvidia(relpattern):
    hits = []
    for sp in _site_packages():
        base = os.path.join(sp, "nvidia", relpattern)
        hits.extend(glob.glob(base, recursive=True))
    return hits


def _copy_if_needed(src, dst):
    if os.path.exists(dst) and os.path.getsize(dst) == os.path.getsize(src):
        return
    shutil.copy2(src, dst)


def ensure_cuda(verbose=False):
    """Prepara CUDA_HOME desde pip y devuelve True si numba ve la GPU."""

    # 1) ¿Ya funciona? (Colab/Linux con toolkit del sistema)
    try:
        from numba import cuda
        if cuda.is_available():
            if verbose:
                print("[cuda_compat] CUDA ya disponible (toolkit del sistema)")
            return True
    except Exception:
        pass

    # 2) Ensamblar CUDA_HOME desde los paquetes pip 'nvidia-*'
    nvvm = _find_nvidia(os.path.join("cuda_nvcc", "nvvm", "bin", "nvvm*.dll"))
    if not nvvm:
        if verbose:
            print("[cuda_compat] NO VERIFICADO: sin nvvm.dll (pip nvidia-cuda-nvcc-cu12)")
        return False

    home = os.path.join(os.environ.get("TEMP", "."), _HOME_DIRNAME)
    nvvm_bin = os.path.join(home, "nvvm", "bin")
    nvvm_dev = os.path.join(home, "nvvm", "libdevice")
    bin_dir = os.path.join(home, "bin")
    for d in (nvvm_bin, nvvm_dev, bin_dir):
        os.makedirs(d, exist_ok=True)

    for src in nvvm:
        _copy_if_needed(src, os.path.join(nvvm_bin, os.path.basename(src)))
    for src in _find_nvidia(os.path.join("cuda_nvcc", "nvvm", "libdevice", "libdevice*.bc")):
        _copy_if_needed(src, os.path.join(nvvm_dev, os.path.basename(src)))
    for src in _find_nvidia(os.path.join("cuda_runtime", "bin", "cudart*.dll")):
        _copy_if_needed(src, os.path.join(bin_dir, os.path.basename(src)))
    for src in _find_nvidia(os.path.join("cuda_nvrtc", "bin", "*.dll")):
        _copy_if_needed(src, os.path.join(bin_dir, os.path.basename(src)))
    for src in _find_nvidia(os.path.join("cuda_nvcc", "bin", "ptxas.exe")):
        _copy_if_needed(src, os.path.join(bin_dir, os.path.basename(src)))

    os.environ["CUDA_HOME"] = home
    os.environ["CUDA_PATH"] = home
    os.environ["PATH"] = os.pathsep.join([bin_dir, nvvm_bin, os.environ.get("PATH", "")])

    # 3) Invalidar la caché de rutas de numba si ya se evaluó
    try:
        from numba.cuda import cuda_paths
        if hasattr(cuda_paths.get_cuda_paths, "_cached_result"):
            del cuda_paths.get_cuda_paths._cached_result
    except Exception:
        pass

    try:
        from numba import cuda
        ok = cuda.is_available()
        if verbose:
            print(f"[cuda_compat] CUDA_HOME={home} -> disponible={ok}")
        return ok
    except Exception as exc:  # pragma: no cover
        if verbose:
            print(f"[cuda_compat] error: {exc!r}")
        return False


if __name__ == "__main__":
    print("CUDA disponible:", ensure_cuda(verbose=True))
