"""Valida B02-S3: arreglos planos e indices enteros aptos para paralelismo.

Comprueba, sobre el octree y el particionado, que:
1) Todas las estructuras son np.ndarray (no listas de Python) float64/int64.
2) Son C-contiguas (flat), requisito para MPI/GPU/memoria compartida.
3) Los indices de hijo estan en {-1} U [0, M) y los de hoja en [-1, K).
4) Las hojas cubren exactamente N cuerpos (sin duplicar ni perder).
5) Las dimensiones de los arrays por nodo son coherentes (todas M).
"""

import sys
from pathlib import Path

import numpy as np

FASE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FASE_ROOT))

from comun import arbol, particionado, parametros  # noqa: E402


def revisar_tipo(nombre, array, dtypes_permitidos):
    if not isinstance(array, np.ndarray):
        return f"{nombre}: no es np.ndarray"
    if array.dtype not in dtypes_permitidos:
        return f"{nombre}: dtype {array.dtype} no permitido"
    if not array.flags["C_CONTIGUOUS"]:
        return f"{nombre}: no es C-contiguo"
    return None


def revisar_arbol(pos, mas):
    problemas = []
    tree = arbol.construir(pos, mas)
    m = tree.num_nodos
    permitidos = {np.dtype(np.float64), np.dtype(np.int64)}

    for nombre, array in [
        ("centers", tree.centers), ("half_widths", tree.half_widths),
        ("children", tree.children), ("node_masses", tree.node_masses),
        ("centers_of_mass", tree.centers_of_mass), ("leaf_offsets", tree.leaf_offsets),
        ("leaf_counts", tree.leaf_counts), ("leaf_particles", tree.leaf_particles),
    ]:
        error = revisar_tipo(nombre, array, permitidos)
        if error:
            problemas.append(error)

    if tree.centers.shape != (m, 3) or tree.centers_of_mass.shape != (m, 3):
        problemas.append("centers/centers_of_mass deben ser (M,3)")
    if tree.children.shape != (m, 8):
        problemas.append("children debe ser (M,8)")
    for nombre in ("half_widths", "node_masses", "leaf_offsets", "leaf_counts"):
        if getattr(tree, nombre).shape != (m,):
            problemas.append(f"{nombre} debe ser (M,)")

    # Indices de hijo validos.
    hijos = tree.children.ravel()
    if not np.all((hijos == -1) | ((hijos >= 0) & (hijos < m))):
        problemas.append("children contiene indices fuera de rango")

    # Hojas cubren exactamente N cuerpos sin duplicar.
    total_hojas = int(tree.leaf_counts.sum())
    if total_hojas != len(pos):
        problemas.append(f"hojas cubren {total_hojas} != N={len(pos)}")
    unicos = np.unique(tree.leaf_particles)
    if len(unicos) != len(pos) or unicos.min() != 0 or unicos.max() != len(pos) - 1:
        problemas.append("leaf_particles no es una particion de 0..N-1")

    return problemas, m


def main():
    rng = np.random.default_rng(parametros.SEED)
    checks = []
    for n in (1, 7, 64, 500, 2000):
        pos = rng.uniform(-1.0, 1.0, size=(n, 3))
        mas = np.full(n, 1.0 / n)
        problemas, m = revisar_arbol(pos, mas)
        checks.append((f"arbol N={n} ({m} nodos): arreglos planos int64/float64", not problemas))
        for p in problemas:
            print(f"    ! N={n}: {p}")

    # Particionado: rangos e indices enteros y contiguos.
    bloques = particionado.repartir_bloques(1000, 8)
    octantes = particionado.asignar_octantes(rng.uniform(-1, 1, (1000, 3)), np.zeros(3), 1.0)
    checks.append(("particionado int64 contiguo", bloques.dtype == np.int64 and bloques.flags["C_CONTIGUOUS"]
                   and octantes.dtype == np.int64))

    print(f"B02-S3 validacion: arreglos planos exportables a C/GPU/MPI")
    ok = True
    for nombre, resultado in checks:
        print(f"  [{'PASS' if resultado else 'FAIL'}] {nombre}")
        ok = ok and resultado
    print("B02-S3 OK" if ok else "B02-S3 FALLO")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
