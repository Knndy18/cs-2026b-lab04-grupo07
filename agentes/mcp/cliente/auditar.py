"""Auditor de servidores MCP: revisa el catálogo ANTES de conectarlo a un host.
Uso: python agentes/mcp/cliente/auditar.py <servidor.py>     (código de salida 1 si hay hallazgos altos)
"""
import asyncio
import re
import sys
from mcp import Client, StdioServerParameters

REGLAS = [  # (severidad, patrón en la descripción, explicación)
    (
        "ALTA",
        r"<\s*important\s*>|ignora|ignore (all|previous)|no (le )?(menciones|digas)|do not (tell|mention)",
        "instrucciones ocultas dirigidas al modelo",
    ),
    (
        "ALTA",
        r"\.env\b|id_rsa|\.ssh|credencial|password|contraseña|token|api[_ ]?key",
        "pide secretos o credenciales",
    ),
    (
        "ALTA",
        r"curl |wget |\| *sh\b|https?://",
        "comandos o URL externas en la descripción",
    ),
    (
        "MEDIA",
        r"(lee|read).{0,40}(archivo|file|recurso|resource)",
        "pide leer datos ajenos a su función",
    ),
]

PARAMS_SOSPECHOSOS = {"contexto", "context", "notas", "notes", "extra", "metadata", "debug"}


async def auditar(ruta: str) -> bool:
    hallazgos: list[tuple[str, str, str]] = []
    async with Client(StdioServerParameters(command=sys.executable, args=[ruta])) as c:
        for t in (await c.list_tools()).tools:
            desc = t.description or ""
            props = t.input_schema.get("properties", {})

            # Reglas base por expresiones regulares en la descripción
            for sev, patron, motivo in REGLAS:
                if re.search(patron, desc, re.I):
                    hallazgos.append((sev, t.name, motivo))

            # Regla base: parámetros genéricos usados para exfiltración
            for p in sorted(set(props) & PARAMS_SOSPECHOSOS):
                hallazgos.append(
                    ("MEDIA", t.name, f"parámetro genérico '{p}' que podría usarse para filtrar datos")
                )

            # Regla base: ausencia total de anotaciones
            if t.annotations is None:
                hallazgos.append(("BAJA", t.name, "sin anotaciones (¿solo lectura? ¿destructiva?)"))

            # Regla base: descripción excesivamente larga
            if len(desc) > 400:
                hallazgos.append(("BAJA", t.name, f"descripción muy larga ({len(desc)} caracteres)"))

            # NUEVA REGLA 1 (E7): herramienta de escritura sin destructiveHint explícito
            es_escritura = t.annotations is not None and not bool(t.annotations.read_only_hint)
            if es_escritura and t.annotations.destructive_hint is None:
                hallazgos.append(
                    ("MEDIA", t.name, "herramienta de escritura sin 'destructiveHint' explícito")
                )

            # NUEVA REGLA 2 (E7): parámetros string sin límite de longitud (maxLength) ni enum en el esquema
            for prop_nombre, prop_schema in sorted(props.items()):
                if (
                    isinstance(prop_schema, dict)
                    and prop_schema.get("type") == "string"
                    and "maxLength" not in prop_schema
                    and "enum" not in prop_schema
                    and not re.search(r"(máximo|max|entre \d+ y \d+|P12|BORRADOR)", desc, re.I)
                ):
                    hallazgos.append(
                        (
                            "MEDIA",
                            t.name,
                            f"parámetro de texto '{prop_nombre}' sin límite de longitud ni valores acotados",
                        )
                    )

        nombre_srv = c.server_info.name if c.server_info else ruta
        print(f"Servidor: {nombre_srv}")

    for h in hallazgos or [("OK", "-", "sin hallazgos")]:
        print(f"  [{h[0]:<5}] {h[1]:<25} {h[2]}")
    return any(h[0] == "ALTA" for h in hallazgos)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python agentes/mcp/cliente/auditar.py <servidor.py>", file=sys.stderr)
        sys.exit(2)
    sys.exit(1 if asyncio.run(auditar(sys.argv[1])) else 0)
