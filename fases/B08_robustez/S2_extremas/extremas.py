"""B08-S2: robustez numérica en entradas extremas, N pequeño para oráculo."""
import sys
from pathlib import Path
import numpy as np
F=Path(__file__).resolve().parents[2]; sys.path[:0]=[str(F/'B01_oraculo'/'S1_referencia'),str(F/'B02_arquitectura')]
import nbody_reference as ref
from comun import arbol, recorrido
def rel(a,b): return np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-300)
rng=np.random.default_rng(81); cases={"hiperdensa":rng.normal(0,1e-7,(128,3)),"outliers":np.vstack((rng.normal(0,.1,(126,3)),[[1e4,0,0],[-1e4,0,0]])),"asimetrica":np.column_stack((rng.exponential(1,128),rng.normal(0,.02,128),rng.normal(0,.02,128)))}
for name,p in cases.items():
 m=np.full(len(p),1/len(p)); direct=ref.accelerations(p,m,.02); bh=recorrido.aceleraciones(arbol.construir(p,m),.5,.02)
 assert np.isfinite(bh).all(); print(f"{name}: error_rel={rel(bh,direct):.3e}, finito=SI")
print("PASS B08-S2")
