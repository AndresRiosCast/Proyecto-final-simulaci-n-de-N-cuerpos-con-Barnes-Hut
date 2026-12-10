# B02-S4 — Pruebas de casos borde

Robustez del paquete `comun` frente a entradas extremas y degeneradas.

## Casos cubiertos (`validar_borde.py`)

| Caso | Comportamiento esperado |
|---|---|
| N=1 | Aceleración nula (no hay otro cuerpo) |
| Cuerpos coincidentes (misma posición) + ε>0 | Aceleración finita, sin NaN/inf |
| ε = 1e3 (suavizado enorme) | Fuerza despreciable `|a| < 1e-6` |
| Semilla fija repetida | Estado idéntico bit a bit |
| dt = 1e-7 (paso diminuto) | Estado final finito |
| Posición NaN / masa 0 / N=0 | `ValueError` |
| N=2000 | Construye y da aceleraciones finitas |

## Nota sobre cuerpos coincidentes

Con `ε = 0` dos cuerpos en la misma posición producen `0/0 → NaN`; por eso el
suavizado Plummer **exige** `ε > 0` en ese caso. Con `ε > 0` siempre es finito.

## Ejecución

```bash
bash fases/B02_arquitectura/S4_casos_borde/pruebas.sh
```

## Resultado

`B02-S4 OK` — 7/7 casos borde en PASS.
