"""Curvas de Morton (Z-order) para localidad espacial y particionado.

Codifica cada posición en un entero de 64 bits intercalando los bits de las
coordenadas cuantizadas. Ordenar por ese código agrupa cuerpos cercanos en
memoria (localidad de caché) y permite repartir bloques contiguos a procesos.

Sin punteros: códigos uint64 y permutaciones int64.
"""

import numpy as np

BITS_POR_EJE = 21  # 3*21 = 63 bits <= 64


def _intercalar_bits(x, y, z, bits):
    """Intercala bits de x,y,z en un solo entero de 3*bits bits (Z-order)."""
    code = np.zeros_like(x, dtype=np.uint64)
    for i in range(bits):
        code |= (np.uint64(1) << np.uint64(3 * i)) * ((x >> np.uint64(i)) & np.uint64(1))
        code |= (np.uint64(1) << np.uint64(3 * i + 1)) * ((y >> np.uint64(i)) & np.uint64(1))
        code |= (np.uint64(1) << np.uint64(3 * i + 2)) * ((z >> np.uint64(i)) & np.uint64(1))
    return code


def codigo_morton(positions, bits=BITS_POR_EJE):
    """Código Z-order (uint64) de cada posición dentro del cubo envolvente."""
    positions = np.asarray(positions, dtype=np.float64)
    if positions.ndim != 2 or positions.shape[1] != 3:
        raise ValueError("positions debe tener forma (N, 3)")
    if not (1 <= bits <= BITS_POR_EJE):
        raise ValueError(f"bits debe estar en [1, {BITS_POR_EJE}]")
    bounds_min = positions.min(axis=0)
    extent = positions.max(axis=0) - bounds_min
    escala = np.nextafter(np.uint64(1) << np.uint64(bits), np.uint64(0))  # (2^bits - 1)

    normalizada = np.zeros_like(positions)
    positivo = extent > 0.0
    normalizada[:, positivo] = (positions[:, positivo] - bounds_min[positivo]) / extent[positivo]
    cuantizada = np.clip(normalizada * (2**bits - 1), 0, 2**bits - 1).astype(np.uint64)

    return _intercalar_bits(cuantizada[:, 0], cuantizada[:, 1], cuantizada[:, 2], bits)


def orden_morton(positions, bits=BITS_POR_EJE):
    """Permutación int64 que ordena los cuerpos por código de Morton."""
    codes = codigo_morton(positions, bits)
    return np.argsort(codes, kind="stable").astype(np.int64)


def reordenar(positions, velocities, masses, bits=BITS_POR_EJE):
    """Devuelve estado reordenado por Morton y la permutación aplicada."""
    perm = orden_morton(positions, bits)
    return (np.asarray(positions)[perm], np.asarray(velocities)[perm],
            np.asarray(masses)[perm], perm)


def _autochequeo():
    pos = np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0], [0.0, 0.0, 0.5]], dtype=np.float64)
    codes = codigo_morton(pos)
    assert codes.dtype == np.uint64 and codes[0] < codes[1]
    perm = orden_morton(pos)
    assert perm.dtype == np.int64 and perm[0] == 0
    return "morton OK"


if __name__ == "__main__":
    print(_autochequeo())
