"""Genera la figura comparativa de compuertas a partir de trazas JSON reales (E5)."""

import json
import pathlib

import matplotlib.pyplot as plt

RAIZ = pathlib.Path(__file__).resolve().parents[2]
TRAZAS = RAIZ / "trazas"
SALIDA = RAIZ / "docs" / "lab12" / "figuras" / "compuertas-comparacion.png"

ORDEN_COMPUERTAS = [
    "Dependencias aprobadas",
    "Pruebas",
    "Cobertura",
    "Ruff (estilo y errores)",
    "Bandit (seguridad)",
    "Radon (complejidad)",
    "Secretos en el código",
    "Frontera arquitectónica",
]

ETIQUETAS_CORTO = [
    "Dependencias",
    "Pruebas",
    "Cobertura >=85%",
    "Ruff",
    "Bandit",
    "Radon (<=B)",
    "Secretos",
    "Frontera FF-03",
]


def cargar_estado(nombre_json: str) -> dict:
    """Carga una traza de compuertas generada por calidad/verificar.py."""
    return json.loads((TRAZAS / nombre_json).read_text(encoding="utf-8"))


def main() -> None:
    """Construye y guarda la comparativa visual entre v0, v1 y reporte SDD+TDD."""
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    versiones = [
        ("v0: Prompt vago\n(rama descartable)", cargar_estado("calidad_exportar_v0.json")),
        ("v1: Parcial\n(sin OWASP)", cargar_estado("calidad_exportar_v1.json")),
        ("Final: SDD + TDD\n(reportes.py)", cargar_estado("calidad_reportes.json")),
    ]

    fig, (ax_tot, ax_mat) = plt.subplots(
        1,
        2,
        figsize=(12.5, 5.2),
        gridspec_kw={"width_ratios": [1.0, 1.45]},
    )

    nombres = [v[0] for v in versiones]
    aprobadas = [sum(1 for c in ORDEN_COMPUERTAS if v[1][c]["ok"]) for v in versiones]
    colores = ["#c0392b", "#d68910", "#1e8449"]
    barras = ax_tot.bar(nombres, aprobadas, color=colores, width=0.55)
    ax_tot.set_ylim(0, 9.2)
    ax_tot.set_ylabel("Compuertas aprobadas (de 8)")
    ax_tot.set_title("Resumen por enfoque de desarrollo")
    ax_tot.axhline(8, color="#1e8449", linestyle="--", linewidth=1.0, alpha=0.7)
    for barra, val in zip(barras, aprobadas, strict=True):
        ax_tot.text(
            barra.get_x() + barra.get_width() / 2,
            val + 0.25,
            f"{val}/8",
            ha="center",
            va="bottom",
            fontweight="bold",
        )

    matriz = [[1 if v[1][c]["ok"] else 0 for v in versiones] for c in ORDEN_COMPUERTAS]
    ax_mat.imshow(matriz, cmap="RdYlGn", vmin=0, vmax=1, aspect="auto")
    ax_mat.set_xticks(range(len(versiones)))
    ax_mat.set_xticklabels(["v0 (vago)", "v1 (parcial)", "Final (SDD+TDD)"])
    ax_mat.set_yticks(range(len(ETIQUETAS_CORTO)))
    ax_mat.set_yticklabels(ETIQUETAS_CORTO)
    ax_mat.set_title("Matriz de verificación por compuerta")
    for fila_idx, comp in enumerate(ORDEN_COMPUERTAS):
        for col_idx, (_, datos) in enumerate(versiones):
            ok = datos[comp]["ok"]
            texto = "PASA" if ok else "FALLA"
            ax_mat.text(
                col_idx,
                fila_idx,
                texto,
                ha="center",
                va="center",
                color="#111111",
                fontweight="bold",
                fontsize=9,
            )

    fig.suptitle(
        "Lab 12 · Experimento E5: Prompt vago vs. Flujo SDD + TDD (8 compuertas)",
        fontsize=12,
        fontweight="bold",
    )
    fig.tight_layout()
    fig.savefig(SALIDA, dpi=150)
    plt.close(fig)
    print(f"Figura generada en: {SALIDA}")


if __name__ == "__main__":
    main()
