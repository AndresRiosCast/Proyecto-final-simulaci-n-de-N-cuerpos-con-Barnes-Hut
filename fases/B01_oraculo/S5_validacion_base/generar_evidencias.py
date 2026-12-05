"""Genera capturas e informe PDF detallado con resultados reales de B01-S5."""

from pathlib import Path
from textwrap import wrap

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from suite_validacion import APPROX_FORCE_ERROR_MAX, ENERGY_DRIFT_MAX, EXACT_FORCE_ERROR_MAX, run_suite


PHASE_DIR = Path(__file__).resolve().parent
CAPTURES_DIR = PHASE_DIR / "capturas"
REPORTS_DIR = PHASE_DIR / "informe_local"
PDF_PATH = REPORTS_DIR / "B01-S5_informe.pdf"


def _text_page(pdf, title, sections):
    figure = plt.figure(figsize=(8.27, 11.69))
    figure.text(0.08, 0.95, title, fontsize=18, fontweight="bold", va="top")
    y = 0.90
    for heading, body in sections:
        figure.text(0.08, y, heading, fontsize=12, fontweight="bold", va="top")
        y -= 0.028
        for line in wrap(body, width=94):
            figure.text(0.08, y, line, fontsize=10, va="top")
            y -= 0.018
        y -= 0.022
    figure.text(0.08, 0.04, "B01-S5 · Evidencia local reproducible · Sin benchmark de gran escala", fontsize=8)
    pdf.savefig(figure)
    plt.close(figure)


def _figure_page(pdf, title, image_path, caption):
    figure = plt.figure(figsize=(8.27, 11.69))
    figure.text(0.08, 0.95, title, fontsize=16, fontweight="bold", va="top")
    axis = figure.add_axes((0.08, 0.28, 0.84, 0.58))
    axis.imshow(plt.imread(image_path))
    axis.axis("off")
    y = 0.22
    for line in wrap(caption, width=100):
        figure.text(0.08, y, line, fontsize=10, va="top")
        y -= 0.020
    figure.text(0.08, 0.04, f"Captura incorporada: {image_path.name}", fontsize=8)
    pdf.savefig(figure)
    plt.close(figure)


def _captures(results):
    names = list(results["force_errors"])
    exact = [results["force_errors"][name]["theta_0"] for name in names]
    approximate = [results["force_errors"][name]["theta_0_5"] for name in names]
    force_path = CAPTURES_DIR / "01_error_fuerzas.png"
    figure, axis = plt.subplots(figsize=(8, 4.8), constrained_layout=True)
    x_values = range(len(names))
    axis.bar([x - 0.18 for x in x_values], exact, width=0.36, label="theta=0")
    axis.bar([x + 0.18 for x in x_values], approximate, width=0.36, label="theta=0.5")
    axis.axhline(EXACT_FORCE_ERROR_MAX, color="tab:green", linestyle="--", label="límite theta=0")
    axis.axhline(APPROX_FORCE_ERROR_MAX, color="tab:red", linestyle="--", label="límite theta=0.5")
    axis.set_yscale("log")
    axis.set_xticks(list(x_values), names)
    axis.set_ylabel("error relativo de fuerza")
    axis.set_title("Barnes–Hut frente al oráculo O(N²), N=64")
    axis.legend(fontsize=8)
    axis.grid(axis="y", alpha=0.25)
    figure.savefig(force_path, dpi=160)
    plt.close(figure)

    timings = results["baseline_timings"]
    timing_keys = ["tree_build_seconds", "force_seconds", "integration_seconds"]
    timing_path = CAPTURES_DIR / "02_tiempos_fases.png"
    figure, axis = plt.subplots(figsize=(8, 4.8), constrained_layout=True)
    bars = axis.bar(["árbol", "fuerzas", "integración"], [timings[key] for key in timing_keys], color="#286090")
    axis.bar_label(bars, labels=[f"{timings[key]:.4f} s" for key in timing_keys], padding=3)
    axis.set_ylabel("segundos")
    axis.set_title("Línea base secuencial: N=128, 10 pasos, theta=0.5")
    axis.grid(axis="y", alpha=0.25)
    figure.savefig(timing_path, dpi=160)
    plt.close(figure)
    return force_path, timing_path


def _report(results, force_path, timing_path):
    parameters = results["parameters"]
    timing = results["baseline_timings"]
    theta_summary = "; ".join(
        f"{name}: {values['theta_0_5']:.3e}" for name, values in results["force_errors"].items()
    )
    with PdfPages(PDF_PATH) as pdf:
        _text_page(pdf, "Informe técnico local — B01-S5", [
            ("Objetivo", "Consolidar una suite numérica reproducible y una línea base secuencial antes de introducir paralelismo. La suite compara fuerzas con el oráculo O(N²), comprueba conservación de energía y registra tiempos por fase."),
            ("Parámetros", f"Semilla={parameters['seed']}, N de validación={parameters['validation_n']}, N de línea base={parameters['baseline_n']}, pasos={parameters['baseline_steps']}, dt={parameters['dt']}, epsilon={parameters['epsilon']} y theta={parameters['theta']}."),
            ("Honestidad de medición", "Las cifras de tiempo pertenecen a esta ejecución local y a un caso pequeño. No representan rendimiento para N entre 20k y 200k ni resultados de Colab."),
        ])
        _text_page(pdf, "Metodología y criterios de aceptación", [
            ("Fuerzas", "Para cada una de las cuatro distribuciones de S4 se calcula la aceleración directa O(N²), la aceleración Barnes–Hut exacta con theta=0 y la aproximada con theta=0.5. Se exige error <= 1e-14 para theta=0 y <= 0.10 para theta=0.5."),
            ("Energía", "Una órbita circular de dos masas iguales evoluciona 100 pasos leapfrog con theta=0. La deriva relativa de energía debe ser <= 1e-8."),
            ("Línea base", "Se simulan 128 cuerpos uniformes durante 10 pasos. Se reportan construcción de árbol, recorrido de fuerzas e integración/gestión. Los resultados finitos son obligatorios."),
            ("Resultado", f"Deriva energética medida: {results['energy_drift']:.3e} (límite {ENERGY_DRIFT_MAX:.1e}). Errores theta=0.5: {theta_summary}."),
        ])
        _figure_page(pdf, "Captura 1 — Error de fuerzas", force_path, "Cada barra procede de la ejecución actual de suite_validacion.py. theta=0 debe coincidir con el oráculo hasta redondeo; theta=0.5 permite aproximación controlada. Las líneas discontinuas son límites de aceptación, no valores medidos.")
        _figure_page(pdf, "Captura 2 — Tiempos por fase", timing_path, f"Ejecución local medida: árbol={timing['tree_build_seconds']:.6f} s, fuerzas={timing['force_seconds']:.6f} s, integración={timing['integration_seconds']:.6f} s y total={timing['wall_seconds']:.6f} s. Este perfil es diagnóstico, no benchmark.")
        _text_page(pdf, "Reproducibilidad, límites y próximos pasos", [
            ("Comandos", "Desde S5_validacion_base: python suite_validacion.py; python generar_evidencias.py. En Linux/WSL: sh pruebas.sh. La generación de PDF y PNG requiere Matplotlib además de NumPy."),
            ("Cobertura", "La suite atraviesa los artefactos de B01-S1 a B01-S4: oráculo, árbol Barnes–Hut, leapfrog y generadores de distribuciones. Las capturas de este informe se regeneran desde código rastreado por Git."),
            ("No verificado", "No se ejecutaron mediciones para 20k–200k, sanitizers, versiones paralelas ni Colab. Esas tareas quedan fuera de B01-S5 y deben reportarse separadamente cuando se realicen."),
        ])


def main():
    CAPTURES_DIR.mkdir(exist_ok=True)
    REPORTS_DIR.mkdir(exist_ok=True)
    results = run_suite()
    force_path, timing_path = _captures(results)
    _report(results, force_path, timing_path)
    print("EVIDENCIAS B01-S5 OK")
    print(f"capturas: {force_path.name}, {timing_path.name}")
    print(f"informe PDF: {PDF_PATH}")


if __name__ == "__main__":
    main()
