"""Arreglos en memoria compartida para evitar copias entre procesos (B03).

El octree plano y los vectores de estado se publican en bloques
``multiprocessing.shared_memory``: los procesos worker los leen sin copiarlos
(acceso de solo lectura) y escriben sus aceleraciones en un buffer compartido
en rangos disjuntos (sin carreras).

El descriptor que se pasa a los workers solo contiene tipos primitivos
(nombre, dtype, shape) y por tanto es serializable con ``pickle`` en cualquier
plataforma (incluido el arranque ``spawn`` de Windows).
"""

import multiprocessing as mp
from types import SimpleNamespace

import numpy as np
from multiprocessing import shared_memory


def _spec(array):
    """Descriptor serializable de un arreglo: dtype y forma."""
    return {"dtype": array.dtype.str, "shape": tuple(int(s) for s in array.shape)}


def publicar(arrays):
    """Publica ``{nombre: ndarray}`` en memoria compartida.

    Devuelve ``(descriptor, bloques)``:
    - ``descriptor``: dict ``nombre -> {name, dtype, shape}`` (picklable).
    - ``bloques``: dict ``nombre -> SharedMemory`` que el proceso dueño debe
      mantener vivo hasta ``liberar``.
    """
    descriptor = {}
    bloques = {}
    for nombre, array in arrays.items():
        contiguo = np.ascontiguousarray(array)
        shm = shared_memory.SharedMemory(create=True, size=contiguo.nbytes)
        vista = np.ndarray(contiguo.shape, dtype=contiguo.dtype, buffer=shm.buf)
        vista[...] = contiguo
        descriptor[nombre] = {"name": shm.name, **_spec(contiguo)}
        bloques[nombre] = shm
    return descriptor, bloques


def adjuntar(descriptor):
    """Reconstruye vistas numpy sobre los bloques compartidos (sin copia)."""
    vistas = {}
    bloques = {}
    for nombre, spec in descriptor.items():
        shm = shared_memory.SharedMemory(name=spec["name"])
        vistas[nombre] = np.ndarray(
            spec["shape"], dtype=np.dtype(spec["dtype"]), buffer=shm.buf
        )
        bloques[nombre] = shm
    return vistas, bloques


def publicar_paquete(campos):
    """Publica varios arreglos en UN solo bloque (menos aperturas por worker).

    Empaqueta todo el octree y el buffer de aceleraciones en un único bloque
    contiguo. Los workers abren un solo ``SharedMemory`` por tarea en vez de uno
    por arreglo, lo que reduce el overhead de IPC en el particionado dinámico.

    Devuelve ``(descriptor, shm)`` con ``descriptor`` picklable.
    """
    spec = {}
    offset = 0
    for nombre, array in campos.items():
        arr = np.ascontiguousarray(array)
        if offset % 8:
            offset += 8 - offset % 8
        spec[nombre] = {
            "offset": offset,
            "dtype": arr.dtype.str,
            "shape": tuple(int(s) for s in arr.shape),
        }
        offset += arr.nbytes
    total = max(offset, 8)
    shm = shared_memory.SharedMemory(create=True, size=total)
    crudo = np.ndarray((total,), dtype=np.uint8, buffer=shm.buf)
    for nombre, array in campos.items():
        arr = np.ascontiguousarray(array)
        o = spec[nombre]["offset"]
        crudo[o:o + arr.nbytes] = arr.view(np.uint8).ravel()
    descriptor = {"name": shm.name, "total": total, "campos": spec}
    return descriptor, shm


def adjuntar_paquete(descriptor):
    """Reconstruye vistas numpy sobre un paquete en un solo bloque (sin copia)."""
    shm = shared_memory.SharedMemory(name=descriptor["name"])
    vistas = {}
    for nombre, s in descriptor["campos"].items():
        vistas[nombre] = np.ndarray(
            s["shape"], dtype=np.dtype(s["dtype"]), buffer=shm.buf, offset=s["offset"]
        )
    return vistas, shm


def liberar(bloques):
    """Cierra y elimina los bloques (proceso dueño). Un solo shm también vale."""
    iterable = bloques.values() if isinstance(bloques, dict) else [bloques]
    for shm in iterable:
        try:
            shm.close()
        finally:
            try:
                shm.unlink()
            except FileNotFoundError:
                pass


def cerrar(bloques):
    """Cierra los bloques sin eliminarlos (procesos worker). Un solo shm vale."""
    iterable = bloques.values() if isinstance(bloques, dict) else [bloques]
    for shm in iterable:
        try:
            shm.close()
        except Exception:
            pass


# --- empaquetado del octree plano -----------------------------------------

_CAMPOS_ARBOL = (
    "positions",
    "masses",
    "centers",
    "half_widths",
    "children",
    "node_masses",
    "centers_of_mass",
    "leaf_offsets",
    "leaf_counts",
    "leaf_particles",
)


def empaquetar_arbol(tree):
    """Extrae los arreglos contiguos del octree plano en un dict."""
    return {campo: getattr(tree, campo) for campo in _CAMPOS_ARBOL}


def vista_arbol(vistas):
    """Reconstruye un objeto con la misma interfaz de lectura que FlatOctree."""
    return SimpleNamespace(**{campo: vistas[campo] for campo in _CAMPOS_ARBOL})


def _autochequeo():
    origen = {"a": np.arange(6, dtype=np.float64).reshape(2, 3)}
    desc, bloques = publicar(origen)
    vistas, _ = adjuntar(desc)
    assert np.allclose(vistas["a"], origen["a"])
    assert bloques["a"].size == origen["a"].nbytes
    cerrar(_)
    liberar(bloques)
    return "memoria_compartida OK"


if __name__ == "__main__":
    print(_autochequeo())
