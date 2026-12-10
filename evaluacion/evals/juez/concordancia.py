"""Calcula concordancia entre el modelo juez y dos evaluadores humanos.

Mide acuerdo exacto, acuerdo +-1 y kappa de Cohen ponderada con pesos cuadráticos
en la escala discreta 1..5, e informa los casos con desacuerdo >= 2.

Uso:
    python evaluacion/evals/juez/concordancia.py
    python evaluacion/evals/juez/concordancia.py --archivo evaluacion/evals/juez/calificaciones.csv
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any

PARES_COMPARADOS = (
    ("integrante_1", "integrante_2"),
    ("juez", "integrante_1"),
    ("juez", "integrante_2"),
)


def _parsear_puntaje(valor: str | int | None) -> int | None:
    if valor is None:
        return None
    if isinstance(valor, int):
        return valor
    texto = str(valor).strip()
    if not texto or texto.upper() == "PENDIENTE":
        return None
    try:
        numero = int(texto)
    except ValueError:
        return None
    return numero if 1 <= numero <= 5 else None


def calcular_kappa_ponderada(
    puntajes_a: list[int],
    puntajes_b: list[int],
    minimo: int = 1,
    maximo: int = 5,
) -> float:
    """Calcula la kappa de Cohen ponderada con pesos cuadráticos."""
    if len(puntajes_a) != len(puntajes_b):
        raise ValueError("Las listas de puntajes deben tener la misma longitud.")
    if not puntajes_a:
        raise ValueError("Se requiere al menos un puntaje para calcular kappa.")
    amplitud = maximo - minimo
    if amplitud <= 0:
        raise ValueError("La escala debe tener maximo mayor que minimo.")

    n = len(puntajes_a)
    observado = 0.0
    for a, b in zip(puntajes_a, puntajes_b):
        observado += ((a - b) ** 2) / (amplitud**2)
    observado /= n

    niveles = range(minimo, maximo + 1)
    conteo_a = {k: sum(1 for x in puntajes_a if x == k) for k in niveles}
    conteo_b = {k: sum(1 for x in puntajes_b if x == k) for k in niveles}

    esperado = 0.0
    for i in niveles:
        for j in niveles:
            peso = ((i - j) ** 2) / (amplitud**2)
            esperado += peso * (conteo_a[i] / n) * (conteo_b[j] / n)

    if esperado == 0.0:
        return 1.0 if observado == 0.0 else 0.0
    return 1.0 - (observado / esperado)


def evaluar_par(
    puntajes_a: list[int],
    puntajes_b: list[int],
    ids: list[str] | None = None,
) -> dict[str, Any]:
    """Calcula métricas de acuerdo y lista casos con diferencia >= 2."""
    n = len(puntajes_a)
    if n == 0:
        return {
            "n": 0,
            "exacto": None,
            "mas_menos_1": None,
            "kappa_ponderada": None,
            "desacuerdos": [],
        }

    exactos = sum(1 for a, b in zip(puntajes_a, puntajes_b) if a == b)
    cercanos = sum(1 for a, b in zip(puntajes_a, puntajes_b) if abs(a - b) <= 1)
    kappa = calcular_kappa_ponderada(puntajes_a, puntajes_b)

    etiquetas = ids if ids is not None else [str(i + 1) for i in range(n)]
    desacuerdos = [
        {"id": etiqueta, "a": a, "b": b, "diferencia": abs(a - b)}
        for etiqueta, a, b in zip(etiquetas, puntajes_a, puntajes_b)
        if abs(a - b) >= 2
    ]
    return {
        "n": n,
        "exacto": exactos / n,
        "mas_menos_1": cercanos / n,
        "kappa_ponderada": kappa,
        "desacuerdos": desacuerdos,
    }


def cargar_calificaciones(ruta_csv: Path) -> list[dict[str, str]]:
    with ruta_csv.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def analizar_archivo(ruta_csv: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Analiza un CSV de calificaciones y retorna resumen por par y desacuerdos."""
    filas = cargar_calificaciones(ruta_csv)
    total_filas = len(filas)
    resultados: list[dict[str, Any]] = []
    desacuerdos_globales: list[dict[str, Any]] = []

    for col_a, col_b in PARES_COMPARADOS:
        ids: list[str] = []
        vals_a: list[int] = []
        vals_b: list[int] = []
        for fila in filas:
            pa = _parsear_puntaje(fila.get(col_a))
            pb = _parsear_puntaje(fila.get(col_b))
            if pa is not None and pb is not None:
                ids.append(fila.get("id_respuesta", "").strip())
                vals_a.append(pa)
                vals_b.append(pb)

        metricas = evaluar_par(vals_a, vals_b, ids)
        metricas["par"] = f"{col_a} vs {col_b}"
        metricas["total"] = total_filas
        resultados.append(metricas)

        for d in metricas["desacuerdos"]:
            desacuerdos_globales.append({"par": metricas["par"], **d})

    return resultados, desacuerdos_globales


def imprimir_reporte(resultados: list[dict[str, Any]], desacuerdos: list[dict[str, Any]]) -> None:
    print("Concordancia (pesos cuadraticos en escala 1-5)")
    print(f"{'Par comparado':<28} {'N':>4} {'Exacto':>8} {'+-1':>8} {'Kappa w':>9}")
    print("-" * 62)
    for r in resultados:
        if r["n"] == 0:
            print(f"{r['par']:<28} {0:>4}/ {r['total']:<2} {'PENDIENTE':>24}")
            continue
        print(
            f"{r['par']:<28} {r['n']:>4} "
            f"{r['exacto']:>7.0%} "
            f"{r['mas_menos_1']:>7.0%} "
            f"{r['kappa_ponderada']:>9.2f}"
        )

    print("\nCasos de desacuerdo (diferencia >= 2):")
    if not desacuerdos:
        if all(r["n"] == 0 for r in resultados):
            print("  Pendiente de calificaciones humanas para calcular desacuerdos.")
        else:
            print("  Ninguno.")
    else:
        for d in desacuerdos:
            print(f"  - {d['id']} ({d['par']}): {d['a']} vs {d['b']} (dif={d['diferencia']})")


def main() -> int:
    predeterminado = Path(__file__).resolve().parent / "calificaciones.csv"
    parser = argparse.ArgumentParser(description="Concordancia juez vs evaluadores humanos.")
    parser.add_argument("--archivo", type=Path, default=predeterminado)
    args = parser.parse_args()
    resultados, desacuerdos = analizar_archivo(args.archivo)
    imprimir_reporte(resultados, desacuerdos)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
