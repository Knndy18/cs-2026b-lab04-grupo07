"""Reportes de ventas por puesto para San Camilo en Línea (HU-Exportar-Ventas)."""

import csv
import io
import math
import re
from typing import Iterable

from src.pedidos.liquidacion import liquidar_puesto

_PATRON_PUESTO = re.compile(r"^P\d+$")
_PREFIJOS_PELIGROSOS = ("=", "+", "-", "@")


def _validar_parametros(puesto_id: str, retencion_pct: float) -> str:
    """Valida el identificador del puesto y la tasa de retención."""
    puesto_limpio = puesto_id.strip() if isinstance(puesto_id, str) else ""
    if not _PATRON_PUESTO.fullmatch(puesto_limpio):
        raise ValueError("El identificador de puesto debe tener el formato P seguido de dígitos (ej.: P12).")
    es_num = not isinstance(retencion_pct, bool) and isinstance(retencion_pct, (int, float))
    if not es_num or not math.isfinite(retencion_pct) or not 0.0 <= float(retencion_pct) <= 0.25:
        raise ValueError("La retención debe ser un número finito entre 0.0 y 0.25.")
    return puesto_limpio


def _sanear_celda(texto: str) -> str:
    """Prefija con apóstrofo valores que inician con símbolos de fórmula (OWASP CSV Injection)."""
    return "'" + texto if texto.startswith(_PREFIJOS_PELIGROSOS) else texto


def _agregar_ventas_pagadas(pedidos: Iterable[object], puesto_id: str) -> list[tuple[str, int, float]]:
    """Agrupa cantidad y monto vendido por producto sobre pedidos en estado PAGADO."""
    acumulado: dict[str, tuple[int, float]] = {}
    lineas_puesto = (
        linea
        for pedido in pedidos
        if getattr(pedido, "estado", None) == "PAGADO"
        for linea in getattr(pedido, "lineas", ())
        if getattr(linea, "puesto_id", None) == puesto_id
    )
    for linea in lineas_puesto:
        nombre = str(getattr(linea, "producto", ""))
        cantidad = int(getattr(linea, "cantidad", 0))
        subtotal = round(cantidad * float(getattr(linea, "precio", 0.0)), 2)
        cant_prev, total_prev = acumulado.get(nombre, (0, 0.0))
        acumulado[nombre] = (cant_prev + cantidad, round(total_prev + subtotal, 2))
    return sorted(
        [(prod, cant, total) for prod, (cant, total) in acumulado.items()],
        key=lambda item: (-item[2], item[0]),
    )


def exportar_resumen_ventas_puesto(
    pedidos: Iterable[object],
    puesto_id: str,
    retencion_pct: float = 0.035,
) -> str:
    """Exporta en CSV el resumen de ventas pagadas de un puesto con liquidación neta."""
    puesto_limpio = _validar_parametros(puesto_id, retencion_pct)
    filas_producto = _agregar_ventas_pagadas(pedidos, puesto_limpio)
    liquidacion = liquidar_puesto(
        [total for _, _, total in filas_producto],
        retencion_pct=float(retencion_pct),
    )

    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";", lineterminator="\n")
    escritor.writerow(["producto", "cantidad_vendida", "total_soles"])
    for producto, cantidad, total in filas_producto:
        escritor.writerow([_sanear_celda(producto), str(cantidad), f"{total:.2f}"])
    escritor.writerow(["TOTAL_BRUTO", f"{liquidacion['total_bruto']:.2f}"])
    escritor.writerow(["RETENCION", f"{liquidacion['retencion']:.2f}"])
    escritor.writerow(["TOTAL_NETO", f"{liquidacion['total_neto']:.2f}"])
    return salida.getvalue()
