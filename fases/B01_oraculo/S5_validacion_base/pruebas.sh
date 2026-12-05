#!/usr/bin/env sh
set -eu
python ../S1_referencia/validar.py
python ../S2_barnes_hut/validar_barnes_hut.py
python ../S3_leapfrog_barnes_hut/validar_simulacion.py
python ../S4_distribuciones/validar_distribuciones.py
python suite_validacion.py
python generar_evidencias.py
