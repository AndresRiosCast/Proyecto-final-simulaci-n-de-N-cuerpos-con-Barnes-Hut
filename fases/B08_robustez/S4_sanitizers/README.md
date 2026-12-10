# B08-S4 — Sanitizers final

Windows/MSVC no proporciona Valgrind ni ThreadSanitizer de forma compatible
con estos binarios. B04/B05 conservan sus recetas ASan/UBSan/TSan y se marcan
**NO VERIFICADO** donde la herramienta no existe. CUDA se verificó localmente
con CUDASIM; `compute-sanitizer` continúa **NO VERIFICADO** hasta ejecutarlo
en Colab. `pruebas.sh` no afirma una herramienta que no se ejecutó.
