"""Pruebas de aceptación y seguridad para HU-Exportar-Ventas (TDD — T1)."""

import csv
import importlib
import io
import os

import pytest

from src.pedidos.despues.servicio import LineaPedido, Pedido


def _cargar_modulo():
    nombre_modulo = os.environ.get("MODULO", "src.pedidos.reportes")
    return importlib.import_module(nombre_modulo)


def _filas_csv(texto: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(texto), delimiter=";"))


def _pedido(id_ped: int, estado: str, lineas: list[LineaPedido]) -> Pedido:
    ped = Pedido(id_pedido=id_ped, celular="900000000", distrito="Cercado", lineas=lineas)
    ped.estado = estado
    return ped


def _pedidos_demo() -> list[Pedido]:
    return [
        _pedido(
            1,
            "PAGADO",
            [
                LineaPedido("Manzana Israel", "P12", 2, 4.50),
                LineaPedido("Papaya Arequipeña", "P12", 2, 6.00),
                LineaPedido("Queso Paria", "P34", 1, 28.50),
            ],
        ),
        _pedido(
            2,
            "PAGADO",
            [
                LineaPedido("Papaya Arequipeña", "P12", 1, 6.00),
            ],
        ),
        _pedido(3, "BORRADOR", [LineaPedido("Manzana Israel", "P12", 5, 4.50)]),
        _pedido(4, "CONFIRMADO", [LineaPedido("Naranja Huando", "P12", 4, 5.00)]),
        _pedido(5, "CANCELADO", [LineaPedido("Pera", "P12", 3, 4.00)]),
    ]


def test_exporta_ventas_pagadas_ordenadas_y_totales():
    mod = _cargar_modulo()
    csv_texto = mod.exportar_resumen_ventas_puesto(_pedidos_demo(), "P12")
    filas = _filas_csv(csv_texto)

    assert filas[0] == ["producto", "cantidad_vendida", "total_soles"]
    assert filas[1] == ["Papaya Arequipeña", "3", "18.00"]
    assert filas[2] == ["Manzana Israel", "2", "9.00"]
    assert filas[3:] == [
        ["TOTAL_BRUTO", "27.00"],
        ["RETENCION", "0.95"],
        ["TOTAL_NETO", "26.05"],
    ]


def test_excluye_estados_no_pagados_y_otros_puestos():
    mod = _cargar_modulo()
    csv_texto = mod.exportar_resumen_ventas_puesto(_pedidos_demo(), "P12")

    assert "Queso Paria" not in csv_texto
    assert "Naranja Huando" not in csv_texto
    assert "Pera" not in csv_texto
    assert "28.50" not in csv_texto


def test_desempate_alfabetico_ante_igual_monto():
    mod = _cargar_modulo()
    pedidos = [
        _pedido(
            10,
            "PAGADO",
            [
                LineaPedido("Zapallo", "P12", 1, 10.00),
                LineaPedido("Acelga", "P12", 2, 5.00),
            ],
        )
    ]
    filas = _filas_csv(mod.exportar_resumen_ventas_puesto(pedidos, "P12"))
    assert filas[1][0] == "Acelga"
    assert filas[2][0] == "Zapallo"


@pytest.mark.parametrize(
    "nombre",
    [
        '=HYPERLINK("http://malicioso.invalid")',
        "+51 999",
        "-1+1",
        "@SUMA(A1)",
    ],
)
def test_proteccion_inyeccion_formulas_csv(nombre: str):
    mod = _cargar_modulo()
    pedidos = [_pedido(20, "PAGADO", [LineaPedido(nombre, "P12", 1, 12.00)])]
    filas = _filas_csv(mod.exportar_resumen_ventas_puesto(pedidos, "P12"))
    assert filas[1][0] == "'" + nombre


def test_puesto_sin_ventas_pagadas_retorna_totales_en_cero():
    mod = _cargar_modulo()
    filas = _filas_csv(mod.exportar_resumen_ventas_puesto(_pedidos_demo(), "P101"))
    assert filas == [
        ["producto", "cantidad_vendida", "total_soles"],
        ["TOTAL_BRUTO", "0.00"],
        ["RETENCION", "0.00"],
        ["TOTAL_NETO", "0.00"],
    ]


@pytest.mark.parametrize("puesto_invalido", ["", "   ", "12", "A12", "P", "P12A"])
def test_rechaza_puesto_id_invalido(puesto_invalido: str):
    mod = _cargar_modulo()
    with pytest.raises(ValueError, match="puesto"):
        mod.exportar_resumen_ventas_puesto(_pedidos_demo(), puesto_invalido)


@pytest.mark.parametrize(
    "retencion_invalida",
    [-0.05, 0.50, float("nan"), float("inf"), True],
)
def test_rechaza_retencion_fuera_de_rango(retencion_invalida: float):
    mod = _cargar_modulo()
    with pytest.raises(ValueError, match="0.0 y 0.25"):
        mod.exportar_resumen_ventas_puesto(_pedidos_demo(), "P12", retencion_pct=retencion_invalida)
