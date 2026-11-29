"""Genera un diagrama de secuencia Mermaid y métricas desde trazas JSON-RPC MCP.

Uso:
    python agentes/mcp/cliente/traza_mcp.py
    python agentes/mcp/cliente/traza_mcp.py --traza agentes/mcp/trazas/mcp_trafico.jsonl --salida agentes/mcp/trazas/secuencia_mcp.mmd
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[3]
TRAZA_DEFECTO = RAIZ / "agentes" / "mcp" / "trazas" / "mcp_trafico.jsonl"
SALIDA_DEFECTO = RAIZ / "agentes" / "mcp" / "trazas" / "secuencia_mcp.mmd"


def cargar_eventos(ruta: Path) -> list[dict[str, Any]]:
    if not ruta.is_file():
        raise FileNotFoundError(f"No se encontró el archivo de traza: {ruta}")
    eventos: list[dict[str, Any]] = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea:
            eventos.append(json.loads(linea))
    return eventos


def _resumen_peticion(mensaje: dict[str, Any]) -> str:
    metodo = mensaje.get("method", "desconocido")
    params = mensaje.get("params") or {}
    if metodo == "tools/call":
        nombre = params.get("name", "?")
        args = params.get("arguments") or {}
        args_txt = ", ".join(f"{k}={v!r}" for k, v in args.items())
        return f"tools/call {nombre}({args_txt})"
    if metodo == "resources/read":
        return f"resources/read {params.get('uri', '?')}"
    if metodo == "prompts/get":
        return f"prompts/get {params.get('name', '?')}"
    return metodo


def _resumen_respuesta(metodo: str, mensaje: dict[str, Any], dt_ms: float) -> tuple[str, bool]:
    if "error" in mensaje:
        err = mensaje["error"]
        return f"JSON-RPC error ({err.get('code')}): {err.get('message')} [{dt_ms:.2f} ms]", True

    res = mensaje.get("result") or {}
    is_error = bool(res.get("isError", False))

    if metodo == "server/discover":
        versiones = ", ".join(res.get("supportedVersions") or [])
        return f"versiones {versiones} + capacidades [{dt_ms:.2f} ms]", False
    if metodo == "tools/list":
        tools = res.get("tools") or []
        return f"{len(tools)} herramientas con esquema [{dt_ms:.2f} ms]", False
    if metodo == "resources/read":
        rtype = res.get("resultType", "complete")
        return f"recurso (resultType={rtype}) [{dt_ms:.2f} ms]", False
    if is_error:
        contenido = res.get("content") or []
        texto = contenido[0].get("text", "error de negocio") if contenido else "error de negocio"
        corto = texto.replace('"', "'")[:75]
        return f"error (isError=true): {corto}... [{dt_ms:.2f} ms]", True

    rtype = res.get("resultType", "complete")
    return f"resultado (resultType={rtype}) [{dt_ms:.2f} ms]", False


def analizar_y_generar(eventos: list[dict[str, Any]]) -> tuple[str, dict[str, Any]]:
    pendientes: dict[Any, tuple[float, str]] = {}
    latencias: dict[str, list[float]] = defaultdict(list)
    bytes_envio: dict[str, int] = defaultdict(int)
    bytes_resp: dict[str, int] = defaultdict(int)
    errores_negocio = 0
    errores_protocolo = 0

    lineas_mmd: list[str] = [
        "sequenceDiagram",
        "    autonumber",
        "    actor H as Humano",
        "    participant A as Agente (host MCP)",
        "    participant S as Servidor MCP sancamilo",
        "",
    ]

    for ev in eventos:
        direccion = ev.get("direccion", "")
        t_ms = float(ev.get("t_ms", 0.0))
        n_bytes = int(ev.get("bytes", 0))
        msg = ev.get("mensaje") or {}
        msg_id = msg.get("id")

        if direccion == "cliente->servidor" and "method" in msg:
            metodo = msg["method"]
            etiqueta = _resumen_peticion(msg).replace('"', "'")
            if msg_id is not None:
                pendientes[msg_id] = (t_ms, metodo)
            bytes_envio[metodo] += n_bytes

            if metodo == "tools/call" and (msg.get("params") or {}).get("name") == "registrar_pedido_borrador":
                lineas_mmd.append("    A->>H: ¿Apruebas registrar_pedido_borrador?")
                lineas_mmd.append("    H-->>A: Sí (aprobado)")

            lineas_mmd.append(f"    A->>S: {etiqueta}")

        elif direccion == "servidor->cliente" and msg_id in pendientes:
            t_inicio, metodo = pendientes.pop(msg_id)
            dt_ms = max(0.0, t_ms - t_inicio)
            latencias[metodo].append(dt_ms)
            bytes_resp[metodo] += n_bytes

            etiqueta_resp, hubo_error = _resumen_respuesta(metodo, msg, dt_ms)
            if "error" in msg:
                errores_protocolo += 1
            elif hubo_error:
                errores_negocio += 1

            flecha = "--x" if hubo_error else "-->>"
            lineas_mmd.append(f"    S{flecha}A: {etiqueta_resp}")

    metricas = {
        "total_mensajes": len(eventos),
        "total_bytes": sum(int(e.get("bytes", 0)) for e in eventos),
        "errores_protocolo": errores_protocolo,
        "errores_negocio": errores_negocio,
        "por_metodo": {
            m: {
                "llamadas": len(vals),
                "latencia_media_ms": round(sum(vals) / len(vals), 2),
                "bytes_envio": bytes_envio[m],
                "bytes_respuesta": bytes_resp[m],
            }
            for m, vals in latencias.items()
        },
    }
    return "\n".join(lineas_mmd) + "\n", metricas


def main() -> None:
    parser = argparse.ArgumentParser(description="Analiza trazas JSON-RPC MCP y genera Mermaid.")
    parser.add_argument("--traza", type=Path, default=TRAZA_DEFECTO, help="Ruta al archivo .jsonl")
    parser.add_argument("--salida", type=Path, default=SALIDA_DEFECTO, help="Ruta de salida .mmd")
    args = parser.parse_args()

    eventos = cargar_eventos(args.traza)
    mermaid, metricas = analizar_y_generar(eventos)

    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(mermaid, encoding="utf-8")

    print(f"Diagrama generado en: {args.salida}")
    print(f"Mensajes totales: {metricas['total_mensajes']} ({metricas['total_bytes']} bytes)")
    print(
        f"Errores protocolo: {metricas['errores_protocolo']} | "
        f"Errores negocio (isError): {metricas['errores_negocio']}"
    )
    print("\nMétricas por método:")
    for metodo, datos in metricas["por_metodo"].items():
        print(
            f"  - {metodo}: {datos['llamadas']} llamada(s), "
            f"latencia media = {datos['latencia_media_ms']:.2f} ms, "
            f"envío = {datos['bytes_envio']} B, respuesta = {datos['bytes_respuesta']} B"
        )


if __name__ == "__main__":
    main()
