"""Cliente explorador stdio para verificar el servidor MCP sancamilo (Paso 3)."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RAIZ = Path(__file__).resolve().parents[3]
SERVIDOR = RAIZ / "agentes" / "mcp" / "servidor_mcp" / "sancamilo_mcp.py"


async def explorar() -> None:
    parametros = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVIDOR)],
    )
    async with Client(parametros) as cliente:
        nombre = cliente.server_info.name if cliente.server_info else "sancamilo"
        print(f"Servidor: {nombre} | protocolo {cliente.protocol_version}")

        tools_res = await cliente.list_tools()
        print("\nHERRAMIENTAS (las elige el modelo):")
        for t in tools_res.tools:
            props = list((t.input_schema.get("properties") or {}).keys())
            firma = ", ".join(props)
            es_lectura = bool(t.annotations and t.annotations.read_only_hint)
            etiqueta = "[solo lectura]" if es_lectura else "[ESCRITURA]"
            schema_out = " (outputSchema)" if t.output_schema else ""
            print(f" - {t.name}({firma}) {etiqueta}{schema_out}")

        res_list = await cliente.list_resources()
        tpl_list = await cliente.list_resource_templates()
        print("\nRECURSOS (los elige la aplicación):")
        for r in res_list.resources:
            print(f" - {r.uri}  {r.title or r.name}")
        for tpl in tpl_list.resource_templates:
            print(f" - {tpl.uri_template}  {tpl.title or tpl.name} (plantilla)")

        prompts_res = await cliente.list_prompts()
        print("\nPROMPTS (los elige el usuario):")
        for p in prompts_res.prompts:
            args = ", ".join(a.name for a in (p.arguments or []))
            print(f" - {p.name}({args})")

        print("\nPRUEBAS DE USO:")

        # 1. Llamada exitosa con salida estructurada (outputSchema / structuredContent)
        r_ok = await cliente.call_tool(
            "pedidos_por_puesto",
            {"puesto_id": "P12", "estado": "PAGADO"},
        )
        print(
            " pedidos_por_puesto(P12, PAGADO) -> "
            f"is_error={r_ok.is_error} | structuredContent={json.dumps(r_ok.structured_content, ensure_ascii=False)}"
        )

        # 2. Llamada con segunda herramienta estructurada
        r_liq = await cliente.call_tool(
            "liquidar_ventas_puesto",
            {"puesto_id": "P12"},
        )
        print(
            " liquidar_ventas_puesto(P12) -> "
            f"structuredContent={json.dumps(r_liq.structured_content, ensure_ascii=False)}"
        )

        # 3. Llamada con argumento inválido -> is_error=True con mensaje útil
        r_err = await cliente.call_tool(
            "pedidos_por_puesto",
            {"puesto_id": "P12", "estado": "ENVIADO"},
        )
        texto_err = " ".join(getattr(c, "text", "") for c in r_err.content)
        print(f" pedidos_por_puesto(ENVIADO) -> is_error = {r_err.is_error} | {texto_err}")

        # 4. Lectura exitosa de recurso plantilla ADR
        adr_ok = await cliente.read_resource("sancamilo://adr/001")
        primera_linea = getattr(adr_ok.contents[0], "text", "").splitlines()[0]
        print(f" read_resource(sancamilo://adr/001) -> {primera_linea}")

        # 5. Rechazo controlado ante intento de path traversal
        try:
            await cliente.read_resource("sancamilo://adr/../../secretos")
            print(" read_resource(../../secretos) -> INESPERADO: no fue rechazado")
        except Exception as exc:
            print(f" read_resource(../../secretos) -> RECHAZADO ({type(exc).__name__}): {exc}")

        # 6. Lectura de prompt del Lab 09
        prompt_res = await cliente.get_prompt(
            "criterios_aceptacion",
            {
                "id_historia": "H1",
                "historia": "Como comerciante quiero registrar queso paria por kilo para mostrarlo en el catálogo.",
            },
        )
        msg = prompt_res.messages[0].content
        texto_prompt = getattr(msg, "text", str(msg)).replace("\n", " ")[:110]
        print(f" get_prompt(criterios_aceptacion) -> {texto_prompt} ...")


if __name__ == "__main__":
    asyncio.run(explorar())
