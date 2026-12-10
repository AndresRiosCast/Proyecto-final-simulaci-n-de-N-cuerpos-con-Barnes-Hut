"""Particionado de trabajo con arreglos contiguos e índices enteros.

Sin punteros: todo son índices enteros (np.int64) y rangos [inicio, fin).
Sirve de base para memoria compartida, MPI y GPU.
"""

import numpy as np

# Códigos de octante en [0, 8): bit0=x, bit1=y, bit2=z.
OCTANTE_DTYPE = np.int64


def asignar_octantes(positions, center, half_width):
    """Octante [0,8) de cada cuerpo respecto a un centro y semiancho."""
    positions = np.asarray(positions, dtype=np.float64)
    if positions.ndim != 2 or positions.shape[1] != 3:
        raise ValueError("positions debe tener forma (N, 3)")
    if half_width <= 0.0:
        raise ValueError("half_width debe ser positivo")
    center = np.asarray(center, dtype=np.float64)
    if center.shape != (3,):
        raise ValueError("center debe tener forma (3,)")
    bits = (positions >= center).astype(OCTANTE_DTYPE)
    return (bits * np.array([1, 2, 4], dtype=OCTANTE_DTYPE)).sum(axis=1)


def centros_hijos(center, half_width, octant):
    """Centro e hijastro geométrico del hijo `octant` (0..7)."""
    offsets = np.array([(octant & 1), (octant >> 1) & 1, (octant >> 2) & 1], dtype=np.float64)
    child_center = center + np.where(offsets > 0.0, 0.5, -0.5) * half_width
    return child_center, 0.5 * half_width


def repartir_bloques(total, num_bloques):
    """Divide [0, total) en `num_bloques` rangos contiguos casi iguales.

    Devuelve un arreglo (num_bloques, 2) de enteros con los pares [inicio, fin).
    """
    total = int(total)
    num_bloques = int(num_bloques)
    if total < 0 or num_bloques < 1:
        raise ValueError("total>=0 y num_bloques>=1 requeridos")
    num_bloques = min(num_bloques, max(total, 1))
    cortes = np.linspace(0, total, num_bloques + 1).round().astype(OCTANTE_DTYPE)
    return np.stack([cortes[:-1], cortes[1:]], axis=1)


def repartir_por_octante(octantes):
    """Agrupa índices por octante (0..7); devuelve lista de arreglos int64."""
    octantes = np.asarray(octantes, dtype=OCTANTE_DTYPE)
    if octantes.ndim != 1:
        raise ValueError("octantes debe ser 1-D")
    grupos = []
    for octant in range(8):
        grupos.append(np.flatnonzero(octantes == octant).astype(OCTANTE_DTYPE))
    return grupos


def _autochequeo():
    pos = np.array([[0.5, 0.5, 0.5], [-1.0, -1.0, -1.0]], dtype=np.float64)
    octs = asignar_octantes(pos, np.zeros(3), 1.0)
    assert octs.dtype == OCTANTE_DTYPE and octs.tolist() == [7, 0]
    bloques = repartir_bloques(10, 3)
    assert bloques.shape == (3, 2) and int(bloques[-1, 1]) == 10
    grupos = repartir_por_octante(octs)
    assert len(grupos) == 8 and grupos[7].tolist() == [0]
    return "particionado OK"


if __name__ == "__main__":
    print(_autochequeo())
