# B02-S1 — Separación estricta de módulos

Separa la implementación de B01 en un paquete reutilizable `comun/` con una
responsabilidad por archivo, base para todas las versiones paralelas.

## Módulos (`fases/B02_arquitectura/comun/`)

| Módulo | Responsabilidad | No hace |
|---|---|---|
| `parametros.py` | Constantes centralizadas + `Parametros` validado | Cálculo físico |
| `particionado.py` | Rangos [inicio,fin) y octantes como índices `int64` | Construir árbol |
| `arbol.py` | Construcción del octree plano (`FlatOctree`) | Recorrer |
| `recorrido.py` | Criterio theta y aceleraciones | Construir / integrar |
| `integracion.py` | Leapfrog kick-drift-kick | Fuerzas |
| `morton.py` | Curvas Z-order (`uint64`) | Fuerzas |

Reglas: arreglos contiguos, índices enteros (`int64`/`uint64`), sin punteros,
parámetros centralizados en `parametros.py`.

## Ejecución

```bash
bash fases/B02_arquitectura/S1_modulos/pruebas.sh
```

## Criterios de éxito (verificados por `validar_modulos.py`)

1. Los 6 módulos importan y pasan su autochequeo.
2. `recorrido` con `theta=0` coincide con el oráculo O(N²): error rel. < 1e-12.
3. `theta=0.5` dentro de tolerancia de aproximación: error rel. < 0.10.
4. Deriva de energía tras 20 pasos < 1e-6.
5. `particionado` y `morton` devuelven índices enteros.

## Resultado

`B02-S1 OK` (ver salida de `pruebas.sh`). Todos los checks en PASS.
