"""Valida B02-S2: curvas de Morton (Z-order) y localidad espacial.

1) El intercalado de bits es correcto en casos conocidos.
2) El orden de Morton es una permutación (biyección) de los índices.
3) Los bloques contiguos en orden Morton ocupan menos volumen espacial que
   los bloques en orden original (mejor localidad de caché / particionado).
"""

import sys
from pathlib import Path

import numpy as np

FASE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FASE_ROOT))

from comun import morton, parametros  # noqa: E402

SEED = parametros.SEED
N = 2000
BLOQUES = 16
MEJORA_MIN = 1.5  # el volumen medio de bloque debe reducirse al menos 1.5x


def volumen_bloques(positions, orden, bloques):
    """Suma de volúmenes de la caja envolvente de cada bloque contiguo."""
    pos = np.asarray(positions)[orden]
    total = 0.0
    cortes = np.linspace(0, len(pos), bloques + 1).round().astype(int)
    for i in range(bloques):
        bloque = pos[cortes[i]:cortes[i + 1]]
        if len(bloque) < 2:
            continue
        extension = bloque.max(axis=0) - bloque.min(axis=0)
        total += float(np.prod(np.maximum(extension, 0.0)))
    return total


def main():
    rng = np.random.default_rng(SEED)
    pos = rng.uniform(-1.0, 1.0, size=(N, 3))
    checks = []

    # 1) Intercalado correcto: cuantizar [0,1] a 2 bits y comprobar Z-order.
    casos = np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]], dtype=np.float64)
    codes = morton.codigo_morton(casos, bits=2)
    checks.append(("Morton: (0,0,0)->0 y (1,1,1)->63",
                   int(codes[0]) == 0 and int(codes[1]) == 63))

    # 2) Biyección.
    perm = morton.orden_morton(pos)
    checks.append(("orden de Morton es biyeccion int64",
                   perm.dtype == np.int64 and np.array_equal(np.sort(perm), np.arange(N))))

    # 3) Localidad: bloques Morton vs orden original.
    vol_original = volumen_bloques(pos, np.arange(N), BLOQUES)
    vol_morton = volumen_bloques(pos, perm, BLOQUES)
    mejora = vol_original / vol_morton if vol_morton > 0 else np.inf
    checks.append((f"Morton reduce volumen de bloque >= {MEJORA_MIN}x", mejora >= MEJORA_MIN))

    print(f"B02-S2 validacion: N={N} seed={SEED} bloques={BLOQUES}")
    print(f"  volumen original: {vol_original:.4f}  volumen Morton: {vol_morton:.4f}")
    print(f"  mejora de localidad: {mejora:.2f}x")
    ok = True
    for nombre, resultado in checks:
        print(f"  [{'PASS' if resultado else 'FAIL'}] {nombre}")
        ok = ok and resultado
    print("B02-S2 OK" if ok else "B02-S2 FALLO")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
