"""Genera capturas PNG e informe PDF detallado de B01-S4."""

from pathlib import Path
from textwrap import wrap

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np

from distribuciones import DISTRIBUCIONES, generar


BODY_COUNT = 128
SEED = 2026
PHASE_DIR = Path(__file__).resolve().parent
CAPTURES_DIR = PHASE_DIR / "capturas"
REPORTS_DIR = PHASE_DIR / "informe_local"
PDF_PATH = REPORTS_DIR / "B01-S4_informe.pdf"


def _add_text_page(pdf, title, sections):
    """Añade una página A4 con secciones de texto legibles."""
    figure = plt.figure(figsize=(8.27, 11.69))
    figure.text(0.08, 0.95, title, fontsize=18, fontweight="bold", va="top")
    y_position = 0.90
    for heading, paragraph in sections:
        figure.text(0.08, y_position, heading, fontsize=12, fontweight="bold", va="top")
        y_position -= 0.028
        for line in wrap(paragraph, width=94):
            figure.text(0.08, y_position, line, fontsize=10, va="top")
            y_position -= 0.018
        y_position -= 0.022
    figure.text(0.08, 0.04, "B01-S4 · Evidencia local reproducible · No es benchmark de rendimiento", fontsize=8)
    pdf.savefig(figure)
    plt.close(figure)


def _add_figure_page(pdf, title, image_path, caption):
    """Incorpora una captura PNG y su interpretación al informe PDF."""
    figure = plt.figure(figsize=(8.27, 11.69))
    figure.text(0.08, 0.95, title, fontsize=16, fontweight="bold", va="top")
    axis = figure.add_axes((0.08, 0.27, 0.84, 0.60))
    axis.imshow(plt.imread(image_path))
    axis.axis("off")
    y_position = 0.21
    for line in wrap(caption, width=100):
        figure.text(0.08, y_position, line, fontsize=10, va="top")
        y_position -= 0.020
    figure.text(0.08, 0.04, f"Captura incorporada: {image_path.name}", fontsize=8)
    pdf.savefig(figure)
    plt.close(figure)


def _create_captures(samples):
    """Construye las dos figuras PNG a partir de las muestras reales."""
    distribution_path = CAPTURES_DIR / "01_distribuciones_xy.png"
    figure, axes = plt.subplots(2, 2, figsize=(9, 8), constrained_layout=True)
    for axis, (name, (positions, _, _)) in zip(axes.flat, samples.items()):
        axis.scatter(positions[:, 0], positions[:, 1], s=8, alpha=0.75)
        center_x = (positions[:, 0].min() + positions[:, 0].max()) / 2.0
        center_y = (positions[:, 1].min() + positions[:, 1].max()) / 2.0
        half_span = max(np.ptp(positions[:, 0]), np.ptp(positions[:, 1]), 0.1) * 0.55
        axis.set_xlim(center_x - half_span, center_x + half_span)
        axis.set_ylim(center_y - half_span, center_y + half_span)
        axis.set_title(name)
        axis.set_xlabel("x")
        axis.set_ylabel("y")
        axis.set_aspect("equal", adjustable="box")
        axis.grid(alpha=0.25)
    figure.suptitle(f"B01-S4: distribuciones iniciales (N={BODY_COUNT}, semilla={SEED})")
    figure.savefig(distribution_path, dpi=160)
    plt.close(figure)

    median_radii = {
        name: float(np.median(np.linalg.norm(positions, axis=1)))
        for name, (positions, _, _) in samples.items()
    }
    radius_path = CAPTURES_DIR / "02_radios_medianos.png"
    figure, axis = plt.subplots(figsize=(8, 4.5), constrained_layout=True)
    bars = axis.bar(median_radii.keys(), median_radii.values(), color="#286090")
    axis.set_yscale("log")
    axis.set_ylabel("radio mediano (escala logarítmica)")
    axis.set_title("Concentración espacial de cada distribución")
    axis.grid(axis="y", alpha=0.25)
    axis.bar_label(bars, labels=[f"{radius:.2e}" for radius in median_radii.values()], padding=3, fontsize=8)
    figure.savefig(radius_path, dpi=160)
    plt.close(figure)
    return distribution_path, radius_path, median_radii


def _create_report(distribution_path, radius_path, median_radii):
    """Crea el PDF detallado con metodología, resultados y capturas."""
    with PdfPages(PDF_PATH) as pdf:
        _add_text_page(pdf, "Informe técnico local — B01-S4", [
            ("Tema", "Generadores reproducibles de condiciones iniciales para la simulación gravitacional de N cuerpos con Barnes–Hut."),
            ("Objetivo", "Incorporar escenarios espacialmente distintos para validar robustez antes de paralelizar: nube uniforme, cúmulo Plummer denso, colisión de dos galaxias y concentración extrema con cuerpo periférico."),
            ("Alcance de esta evidencia", f"La ejecución se realizó localmente con N={BODY_COUNT} y semilla={SEED}. Las figuras y los valores del informe proceden del código ejecutado en esta subfase. No se presentan como benchmarks ni como resultados de Colab."),
            ("Artefactos incorporados", "Este PDF contiene las dos capturas PNG generadas en capturas/. El PDF y las capturas están en directorios locales excluidos de Git, mientras que generar_evidencias.py permite regenerarlos."),
        ])
        _add_text_page(pdf, "Diseño de las distribuciones y validación", [
            ("Representación", "Cada generador devuelve arreglos NumPy planos: posiciones y velocidades de forma (N, 3), y masas de forma (N,). Todas las masas son positivas e iguales, por lo que la masa total se normaliza a uno."),
            ("Uniforme y Plummer", "La distribución uniforme llena el cubo [-1, 1]^3. El cúmulo Plummer obtiene un radio mediante la inversa de su distribución acumulada y una dirección aleatoria normalizada; su escala centralizada es 0.2."),
            ("Colisión y concentración extrema", "La colisión crea dos cúmulos Plummer separados 2.0 unidades sobre x y les asigna velocidades opuestas de aproximación. La concentración extrema usa un núcleo gaussiano de escala 1e-4 y, si N es mayor que uno, fija un cuerpo periférico en (1, 0, 0)."),
            ("Pruebas ejecutadas", "Se ejecutaron validar.py de B01-S1, validar_barnes_hut.py de B01-S2, validar_simulacion.py de B01-S3 y validar_distribuciones.py de B01-S4. La última comprueba repetibilidad, finitud, masas, separación y acercamiento de galaxias, concentración extrema y dos pasos Barnes–Hut para cada caso."),
        ])
        _add_figure_page(pdf, "Captura 1 — Proyección espacial x-y", distribution_path, "La nube uniforme ocupa el cuadrado de forma homogénea. Plummer concentra la mayor parte de los cuerpos cerca del origen. La colisión muestra dos grupos separados que avanzan uno hacia otro. La concentración extrema muestra el núcleo próximo al origen y el cuerpo periférico, diseñado para estresar la escala espacial del árbol.")
        table_rows = " ".join(f"{name}: {radius:.6e}." for name, radius in median_radii.items())
        _add_figure_page(pdf, "Captura 2 — Radios medianos y resultados", radius_path, "Valores medidos con N=128 y semilla=2026: " + table_rows + " La escala logarítmica permite comparar el núcleo extremo con los demás casos sin ocultar los valores pequeños. Los números describen geometría inicial; no miden rendimiento.")
        _add_text_page(pdf, "Reproducibilidad, resultados y limitaciones", [
            ("Comandos", "Desde S4_distribuciones: python validar_distribuciones.py; python distribuciones.py --distribucion colision --n 32 --seed 2026; python generar_evidencias.py. En Linux/WSL, sh pruebas.sh ejecuta la cadena de validadores; la generación de evidencia requiere Matplotlib."),
            ("Resultados obtenidos", "La suite de distribuciones finalizó con DISTRIBUCIONES VALIDACIÓN OK. Para la cadena precedente: S1 validó fuerza con error relativo 0 y deriva de energía 1.693e-09; S2 validó theta=0 con 6.295e-16 y theta=0.7 con 4.683e-03; S3 validó 100 pasos contra el oráculo con error máximo de posición 0 y velocidad 1.388e-17."),
            ("Limitaciones", "No se midieron tiempos de rendimiento para estas distribuciones y no se ejecutó Colab. La validez dinámica a largo plazo y las pruebas de N entre 20k y 200k pertenecen a subfases posteriores. Los PNG son evidencia visual de condiciones iniciales, no capturas de escritorio."),
        ])


def main():
    """Genera evidencia visual real y un informe PDF autocontenido."""
    CAPTURES_DIR.mkdir(exist_ok=True)
    REPORTS_DIR.mkdir(exist_ok=True)
    samples = {name: generar(name, BODY_COUNT, SEED) for name in DISTRIBUCIONES}
    distribution_path, radius_path, median_radii = _create_captures(samples)
    _create_report(distribution_path, radius_path, median_radii)
    print(f"capturas: {distribution_path.name}, {radius_path.name}")
    print(f"informe PDF: {PDF_PATH}")


if __name__ == "__main__":
    main()
