# B01-S4: generadores de distribuciones

## Qué cambió y por qué

Se incorporan cuatro condiciones iniciales reproducibles, todas devueltas como arreglos NumPy planos de posiciones `(N, 3)`, velocidades `(N, 3)` y masas `(N,)` cuya suma es uno:

- `uniforme`: nube homogénea en el cubo `[-1, 1]^3`.
- `plummer`: cúmulo esférico denso con perfil Plummer.
- `colision`: dos cúmulos Plummer separados que avanzan uno hacia el otro.
- `extrema`: núcleo muy concentrado con un único cuerpo periférico para forzar gran contraste espacial.

`generar(nombre, N, semilla)` centraliza la selección. Las funciones rechazan tamaños o escalas inválidos y no dependen del estado aleatorio global.

## Comandos de prueba

Requiere Python 3 y NumPy. Desde esta carpeta, en PowerShell:

```powershell
python ../S1_referencia/validar.py
python ../S2_barnes_hut/validar_barnes_hut.py
python ../S3_leapfrog_barnes_hut/validar_simulacion.py
python validar_distribuciones.py
python distribuciones.py --distribucion colision --n 32 --seed 2026
python generar_evidencias.py
```

En Linux/WSL se puede ejecutar `sh pruebas.sh`.

## Resultado esperado

El validador exige formas correctas, valores finitos, masas positivas y normalizadas, y repetibilidad con semilla fija. También confirma que Plummer es más concentrada que la distribución uniforme, que las dos galaxias se aproximan y que el núcleo extremo mantiene su cuerpo periférico. Finalmente realiza dos pasos Barnes–Hut con cada distribución para detectar estados incompatibles.

Los radios mostrados son métricas descriptivas de la semilla fija; no son mediciones de rendimiento.

## Evidencia e informe local

- `generar_evidencias.py` crea dos PNG legibles para personas a partir de datos reales: una proyección x-y y una comparación de radios medianos. Requiere Matplotlib además de NumPy.
- `capturas/01_distribuciones_xy.png` y `capturas/02_radios_medianos.png`: evidencia PNG local, excluida de Git.
- `informe_local/B01-S4_informe.pdf`: informe técnico detallado con metodología, resultados reales, limitaciones y las dos capturas incorporadas; excluido de Git.

## Qué estudiar

- Cómo la semilla hace reproducible cada caso.
- Qué patrón espacial representa cada distribución y qué desequilibrio puede causar en el árbol.
- Por qué una distribución válida debe tener masas positivas, estado finito y masa total controlada.
