# B01-S3: integración leapfrog con Barnes–Hut

## Qué cambió y por qué

Esta subfase integra el árbol Barnes–Hut secuencial de B01-S2 en un esquema leapfrog kick-drift-kick. Por cada paso se construye el árbol para las posiciones actuales, se calculan aceleraciones, se actualizan velocidad y posición, y se vuelve a calcular la aceleración para el segundo medio paso de velocidad. La función `simulate` recibe los datos y parámetros explícitamente, no modifica los arreglos de entrada y acumula los tiempos de construcción, recorrido e integración/gestión.

`simulation.py` puede ejecutarse directamente desde esta carpeta: resuelve de forma explícita el módulo `barnes_hut.py` de B01-S2. Los valores iniciales y los parámetros de la línea de comandos están centralizados como constantes o argumentos.

## Comandos de prueba

Requiere Python 3 y NumPy. Desde esta carpeta, en PowerShell:

```powershell
python ../S1_referencia/validar.py
python ../S2_barnes_hut/validar_barnes_hut.py
python validar_simulacion.py
python simulation.py --n 32 --steps 4 --theta 0.5 --epsilon 0.02 --dt 0.001 --seed 2026
```

En Linux/WSL se pueden ejecutar los mismos comandos mediante `sh pruebas.sh`.

## Resultado esperado

El validador de esta subfase ejecuta 100 pasos para una órbita circular de dos cuerpos con `theta=0`. Compara posición y velocidad finales contra el oráculo O(N²), exige deriva relativa de energía no mayor que `1e-8` y verifica que una simulación de cero pasos deja el estado intacto. También comprueba que todos los tiempos acumulados sean finitos y no negativos.

La última ejecución local obtuvo deriva de energía `1.693e-09`, error máximo de posición `0.000e+00` y de velocidad `1.388e-17`. Los tiempos mostrados por el programa son diagnósticos locales y no benchmarks.

## Evidencia e informe local

- `capturas/`: evidencia PNG local; el directorio se conserva vacío en Git con `.gitkeep`.
- `informe_local/`: informe editable o PDF local; está excluido de Git.

## Qué estudiar

- Por qué leapfrog usa dos medios pasos de velocidad y conserva mejor la energía que Euler.
- Por qué `theta=0` abre el árbol y permite validar contra el oráculo.
- Qué representa cada tiempo de fase y por qué no debe usarse este caso pequeño como benchmark.
