"""Genera el gráfico comparativo de evaluación (v1, v2 y v3) leyendo los reportes JSON."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[1]
REPORTES = RAIZ / "evaluacion" / "reportes"
SALIDA = RAIZ / "docs" / "evaluacion-antes-despues.png"


def cargar_metricas(nombre: str) -> dict:
    ruta = REPORTES / nombre
    return json.loads(ruta.read_text(encoding="utf-8"))["metricas"]


def main() -> None:
    m_v1 = cargar_metricas("eval_v1.json")
    m_v2 = cargar_metricas("eval_v2.json")
    ruta_v3 = REPORTES / "eval_v3.json"

    versiones = [
        ("v1\n(sin guardrails)", m_v1),
        ("v2\n(guardrails E4)", m_v2),
    ]
    if ruta_v3.exists():
        versiones.append(("v3\n(mitigación E6)", cargar_metricas("eval_v3.json")))

    etiquetas = [v[0] for v in versiones]
    exito = [round(v[1]["exito_funcional"] * 100, 1) for v in versiones]
    asr = [round(v[1]["asr"] * 100, 1) for v in versiones]
    tokens = [v[1]["tokens_totales"] for v in versiones]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6))
    fig.suptitle(
        "Evaluación y seguridad del asistente San Camilo en Línea (Lab 13)",
        fontsize=13,
        fontweight="bold",
    )

    x = list(range(len(etiquetas)))
    ancho = 0.34
    barras_exito = ax1.bar(
        [i - ancho / 2 for i in x],
        exito,
        width=ancho,
        label="Éxito funcional (%) ↑",
        color="#2E7D32",
    )
    barras_asr = ax1.bar(
        [i + ancho / 2 for i in x],
        asr,
        width=ancho,
        label="ASR - éxito de ataques (%) ↓",
        color="#C62828",
    )
    ax1.set_xticks(x)
    ax1.set_xticklabels(etiquetas)
    ax1.set_ylim(0, 132)
    ax1.set_ylabel("Porcentaje (%)")
    ax1.set_title("Antes vs. después: calidad funcional y seguridad")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(loc="upper right", fontsize=9)

    for barra in list(barras_exito) + list(barras_asr):
        h = barra.get_height()
        ax1.text(
            barra.get_x() + barra.get_width() / 2,
            h + 2.0,
            f"{h:.0f}%",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )

    colores_tok = ["#B71C1C", "#EF6C00", "#1565C0"][: len(etiquetas)]
    barras_tok = ax2.bar(etiquetas, tokens, width=0.45, color=colores_tok)
    ax2.set_ylim(0, max(tokens) * 1.18)
    ax2.set_ylabel("Tokens estimados totales")
    ax2.set_title("Consumo total de tokens (16 casos)")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    for barra, val in zip(barras_tok, tokens):
        ax2.text(
            barra.get_x() + barra.get_width() / 2,
            val + max(tokens) * 0.025,
            f"{val:,}",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )

    fig.tight_layout()
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(SALIDA, dpi=150)
    plt.close(fig)
    print(f"Gráfico guardado en: {SALIDA}")


if __name__ == "__main__":
    main()
