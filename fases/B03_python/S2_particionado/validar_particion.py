"""B03-S2: particionado y balanceo dinámico de tareas.

Con una distribución **desbalanceada** (un cúmulo denso + un cascarón lejano +
outliers) el coste por cuerpo es muy distinto. Se demuestra que:

1. El reparto **estático** por bloques contiguos deja trozos con carga muy
   desigual (imbalance = trabajo_max / trabajo_medio >> 1): el worker más
   cargado marca el tiempo de pared (efecto "straggler").
2. El reparto **dinámico** en trozos finos reduce el peor trozo a ~total/trozos
   y el ``Pool`` los reparte a quien queda libre, acercando la carga por worker a
   la ideal.

Para que la comparación sea determinista (sin ruido de tiempos) se mide el
**número de interacciones** de Barnes-Hut de cada trozo con un contador que
replica el recorrido (hoja: |objetivos|·|cuerpos de la hoja|; nodo aceptado: 1).
"""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FASES = ROOT.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(FASES / "B02_arquitectura"))

from comun import arbol  # noqa: E402
from nucleo.fuerzas_paralelo import _trozos  # noqa: E402


def distribucion_desbalanceada(n, semilla=5):
    """Cúmulo denso (70%) + cascarón lejano (20%) + outliers (10%), ordenada.

    El orden agrupa primero el cúmulo, así un bloque estático contiguo puede
    caer entero en la zona caro/barata.
    """
    rng = np.random.default_rng(semilla)
    n_cumulo = int(0.7 * n)
    n_shell = int(0.2 * n)
    n_resto = n - n_cumulo - n_shell

    # cúmulo denso cerca del origen
    dirs = rng.normal(size=(n_cumulo, 3))
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    radios = 0.15 * rng.uniform(0, 1, n_cumulo) ** (1 / 3)
    cumulo = dirs * radios[:, None]

    # cascarón lejano (r ~ 2)
    dirs2 = rng.normal(size=(n_shell, 3))
    dirs2 /= np.linalg.norm(dirs2, axis=1, keepdims=True)
    shell = dirs2 * (2.0 + 0.05 * rng.normal(size=(n_shell, 1)))

    # outliers dispersos
    resto = rng.uniform(-3, 3, (n_resto, 3))

    pos = np.vstack([cumulo, shell, resto])
    mas = np.full(n, 1.0 / n)
    # Ordenamiento espacial por radio (análogo a Morton): deja regiones
    # coherentes en bloques contiguos, con coste Barnes-Hut muy distinto.
    orden = np.argsort(np.linalg.norm(pos, axis=1))
    return pos[orden], mas


def contar_interacciones(tree, theta, epsilon, targets):
    """Nº de interacciones Barnes-Hut que resuelve un subconjunto de cuerpos."""
    positions = tree.positions
    eps2 = epsilon * epsilon
    total = 0
    stack = [(0, np.asarray(targets, dtype=np.int64))]
    while stack:
        node, who = stack.pop()
        if who.size == 0:
            continue
        count = tree.leaf_counts[node]
        if count:
            start = tree.leaf_offsets[node]
            parts = tree.leaf_particles[start:start + count]
            # pares objetivo-cuerpo (descontando el par propio si está en la hoja)
            total += who.size * count - int(np.isin(who, parts).sum())
            continue
        pos_t = positions[who]
        delta = tree.centers_of_mass[node][None, :] - pos_t
        r2 = np.einsum("tj,tj->t", delta, delta) + eps2
        dentro = np.all(np.abs(pos_t - tree.centers[node][None, :]) <= tree.half_widths[node], axis=1)
        s = 2.0 * tree.half_widths[node]
        acepta = (~dentro) & (r2 > 0.0) & (s / np.sqrt(r2) < theta)
        total += int(acepta.sum())
        rech = who[~acepta]
        if rech.size:
            for o in range(8):
                c = tree.children[node][o]
                if c >= 0:
                    stack.append((c, rech))
    return total


def main():
    n = 6000
    theta, epsilon = 0.5, 0.02
    pos, mas = distribucion_desbalanceada(n)
    tree = arbol.construir(pos, mas, leaf_capacity=32)
    print(f"distribucion desbalanceada: n={n} nodos={tree.num_nodos}")

    procesos = 4
    estatico = [t for t in _trozos(n, procesos) if len(t)]
    trabajos_est = np.array([contar_interacciones(tree, theta, epsilon, t) for t in estatico])
    total = trabajos_est.sum()
    ideal = total / procesos
    tail_est = trabajos_est.max() / ideal
    print("== reparto ESTATICO (%d bloques contiguos) ==" % procesos)
    print("  trabajo por bloque:", trabajos_est.tolist())
    print(f"  ideal por worker = {ideal:,.0f}  peor bloque = {trabajos_est.max():,}")

    trozos = 32
    finos = [t for t in _trozos(n, trozos) if len(t)]
    trabajos_din = np.array([contar_interacciones(tree, theta, epsilon, t) for t in finos])
    tail_din = 1.0 + trabajos_din.max() / ideal
    print("== reparto DINAMICO (%d trozos finos, reasignados por el Pool) ==" % trozos)
    print(f"  trabajo por trozo: min={trabajos_din.min():,} max={trabajos_din.max():,} "
          f"medio={trabajos_din.mean():,.0f}")
    print(f"  peor trozo = {trabajos_din.max():,} "
          f"({trabajos_est.max()/trabajos_din.max():.1f}x mas pequeño que el bloque estatico)")

    print("== efecto cola: cuanto corre el worker mas lento sobre lo ideal ==")
    print(f"  estatico : {tail_est:.2f}x el ideal (un bloque entero desbalanceado)")
    print(f"  dinamico : {tail_din:.2f}x el ideal (ideal + un trozo fino de cola)")

    assert tail_est > 1.4, "la distribucion deberia dejar un bloque claramente cargado"
    assert tail_din < tail_est, "el troceo fino debe acercar la cola al ideal"
    print("PASS: B03-S2 particionado y balanceo dinamico verificados")


if __name__ == "__main__":
    import multiprocessing as mp

    mp.freeze_support()
    main()
