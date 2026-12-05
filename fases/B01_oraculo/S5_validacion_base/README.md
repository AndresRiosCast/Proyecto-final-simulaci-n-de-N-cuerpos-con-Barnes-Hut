# B01-S5: suite de validación y línea base secuencial

## Alcance

Esta subfase reúne la validación de B01: compara fuerzas Barnes–Hut contra el oráculo O(N²) para las cuatro distribuciones de S4, mide deriva de energía leapfrog y registra una línea base secuencial por fases. No afirma rendimiento para N grandes ni versiones paralelas.

## Ejecución

Desde esta carpeta, en PowerShell:

```powershell
python suite_validacion.py
python generar_evidencias.py
```

En Linux/WSL: `sh pruebas.sh`. El generador de evidencia requiere Matplotlib.

## Evidencia e informe

- `capturas/01_error_fuerzas.png`: errores medidos por distribución y theta.
- `capturas/02_tiempos_fases.png`: tiempos locales por fase de la línea base.
- `informe_local/B01-S5_informe.pdf`: informe detallado con metodología, resultados reales, limitaciones y ambas capturas incorporadas.

Los PNG y PDF son locales y se regeneran con `generar_evidencias.py`; no se versionan.
