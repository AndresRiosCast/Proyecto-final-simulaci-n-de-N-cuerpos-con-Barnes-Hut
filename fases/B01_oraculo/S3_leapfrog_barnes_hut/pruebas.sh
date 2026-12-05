#!/usr/bin/env sh
set -eu
python ../S1_referencia/validar.py
python ../S2_barnes_hut/validar_barnes_hut.py
python validar_simulacion.py
python simulation.py --n 32 --steps 4 --theta 0.5 --epsilon 0.02 --dt 0.001 --seed 2026
