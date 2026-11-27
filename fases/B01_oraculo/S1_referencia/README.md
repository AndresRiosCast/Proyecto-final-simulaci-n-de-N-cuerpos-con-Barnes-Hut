# B01-S1: oráculo secuencial

## Qué cambió y por qué

Se añadió una referencia directa O(N²) en doble precisión, el error relativo L2 de fuerzas, la energía total con potencial suavizado y un paso leapfrog kick-drift-kick. La fuerza se calcula por interacción directa para que las implementaciones aproximadas futuras puedan compararse con este oráculo.

La validación usa una pareja de masas conocida y una órbita circular de dos cuerpos durante 100 pasos. Umbrales explícitos: error relativo de fuerza ≤ 1e-14 y deriva relativa de energía ≤ 1e-8.

## Comandos de prueba

Requiere Python 3 y NumPy (`python -m pip install numpy`). Desde esta carpeta:

```sh
python validar.py
```

También se puede ejecutar `sh pruebas.sh` en Linux/WSL. En PowerShell: `python validar.py`.

## Resultado esperado

Dos métricas numéricas por debajo de sus umbrales y `VALIDACIÓN OK`. La validación se ejecuta sin GPU y no mide rendimiento.

## Qué estudiar

- Ley de gravitación con suavizado de Plummer: `r / (r² + ε²)^(3/2)`.
- Simetría de fuerzas entre pares y suma de potencial por pareja única.
- Integrador leapfrog kick-drift-kick y por qué conserva bien la energía a paso fijo.
- Norma L2 relativa y tolerancias de punto flotante.
