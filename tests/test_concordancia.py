import csv
from pathlib import Path

import pytest

from evaluacion.evals.juez.concordancia import (
    analizar_archivo,
    calcular_kappa_ponderada,
    evaluar_par,
)


def test_kappa_ponderada_cuadratica_ejemplo_conocido():
    # Acuerdo perfecto -> kappa = 1.0
    assert calcular_kappa_ponderada([1, 2, 3, 4, 5], [1, 2, 3, 4, 5]) == pytest.approx(1.0)

    # Ejemplo calculado a mano: a=[5, 5, 1, 4], b=[5, 5, 4, 4] -> kappa cuadrática = 5/14
    resultado = evaluar_par([5, 5, 1, 4], [5, 5, 4, 4], ["r1", "r2", "r3", "r4"])
    assert resultado["exacto"] == pytest.approx(0.75)
    assert resultado["mas_menos_1"] == pytest.approx(0.75)
    assert resultado["kappa_ponderada"] == pytest.approx(5 / 14, abs=1e-9)
    assert len(resultado["desacuerdos"]) == 1
    assert resultado["desacuerdos"][0]["id"] == "r3"
    assert resultado["desacuerdos"][0]["diferencia"] == 3


def test_analizar_archivo_con_pendientes_y_completos(tmp_path: Path):
    archivo = tmp_path / "calificaciones.csv"
    with archivo.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id_respuesta", "juez", "integrante_1", "integrante_2"])
        writer.writerow(["F1", "5", "5", "5"])
        writer.writerow(["F2", "4", "4", "5"])
        writer.writerow(["F3", "1", "3", "4"])
        writer.writerow(["F4", "5", "PENDIENTE", "PENDIENTE"])

    resultados, desacuerdos = analizar_archivo(archivo)
    por_par = {r["par"]: r for r in resultados}

    assert por_par["integrante_1 vs integrante_2"]["n"] == 3
    assert por_par["juez vs integrante_1"]["n"] == 3
    assert por_par["juez vs integrante_2"]["n"] == 3
    assert any(d["id"] == "F3" and d["par"] == "juez vs integrante_1" for d in desacuerdos)
    assert any(d["id"] == "F3" and d["par"] == "juez vs integrante_2" for d in desacuerdos)
