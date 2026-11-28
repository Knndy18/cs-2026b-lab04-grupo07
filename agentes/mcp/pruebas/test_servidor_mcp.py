import asyncio
import json
import sys
from pathlib import Path

import pytest
from mcp import Client
from mcp.shared.exceptions import MCPError

RAIZ = Path(__file__).resolve().parents[3]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from agentes.mcp.servidor_mcp import sancamilo_mcp as srv


def correr(coro_fn):
    async def _run():
        async with Client(srv.mcp) as cliente:
            return await coro_fn(cliente)

    return asyncio.run(_run())


def _texto(res) -> str:
    return " ".join(getattr(c, "text", "") for c in res.content)


def test_catalogo_estable_y_documentado():
    tools = correr(lambda c: c.list_tools()).tools
    assert [t.name for t in tools] == [
        "buscar_producto",
        "pedidos_por_puesto",
        "liquidar_ventas_puesto",
        "registrar_pedido_borrador",
    ]
    for t in tools:
        assert t.description and len(t.description) > 30, f"{t.name} sin descripción útil"
        assert t.input_schema["type"] == "object"


def test_minimo_privilegio_una_sola_herramienta_de_escritura():
    tools = correr(lambda c: c.list_tools()).tools
    escritura = [t.name for t in tools if not (t.annotations and t.annotations.read_only_hint)]
    assert escritura == ["registrar_pedido_borrador"]

    anot = next(t.annotations for t in tools if t.name == "registrar_pedido_borrador")
    assert anot.read_only_hint is False
    assert anot.destructive_hint is False
    assert anot.idempotent_hint is False
    assert anot.open_world_hint is False


def test_al_menos_una_herramienta_con_salida_estructurada():
    tools = correr(lambda c: c.list_tools()).tools
    con_schema = [t.name for t in tools if t.output_schema is not None]
    assert "liquidar_ventas_puesto" in con_schema

    r = correr(lambda c: c.call_tool("liquidar_ventas_puesto", {"puesto_id": "P12"}))
    assert not r.is_error
    datos = r.structured_content
    assert isinstance(datos, dict)
    assert datos["puesto_id"] == "P12"
    assert datos["cantidad_ventas_pagadas"] == 2
    assert round(datos["total_neto"] + datos["retencion"], 2) == datos["total_bruto"]


def test_buscar_producto_filtra_visibles():
    r = correr(lambda c: c.call_tool("buscar_producto", {"consulta": "Manzana", "puesto_id": "P12"}))
    assert not r.is_error
    datos = json.loads(_texto(r))
    assert datos["total_encontrados"] == 1
    assert datos["productos"][0]["id_producto"] == "PRD-01"


@pytest.mark.parametrize(
    "herramienta,args,pista",
    [
        ("pedidos_por_puesto", {"puesto_id": "P12", "estado": "ENVIADO"}, "Valores válidos"),
        ("buscar_producto", {"puesto_id": "P999"}, "P12, P34, P101, P102"),
        ("liquidar_ventas_puesto", {"puesto_id": "P12", "retencion_pct": 0.9}, "0.0 y 0.25"),
        (
            "registrar_pedido_borrador",
            {
                "puesto_id": "P12",
                "producto_id": "PRD-01",
                "cantidad": 0,
                "distrito": "Cercado",
                "alias_cliente": "CLI-ANON-01",
            },
            "entre 1 y 100",
        ),
    ],
)
def test_entradas_invalidas_lanzan_tool_error_util(herramienta, args, pista):
    r = correr(lambda c: c.call_tool(herramienta, args))
    assert r.is_error is True
    assert pista in _texto(r)


def test_recurso_plantilla_acepta_numero_y_rechaza_traversal():
    res = correr(lambda c: c.read_resource("sancamilo://adr/001"))
    texto = getattr(res.contents[0], "text", "")
    assert "ADR-001" in texto

    async def _leer_invalido(c, uri: str):
        with pytest.raises(MCPError):
            await c.read_resource(uri)

    for uri_mala in ("sancamilo://adr/../../secretos", "sancamilo://adr/abc"):
        correr(lambda c, u=uri_mala: _leer_invalido(c, u))


def test_recursos_estaticos_responden():
    lista = correr(lambda c: c.list_resources()).resources
    uris = {str(r.uri) for r in lista}
    assert "sancamilo://catalogo/puestos" in uris
    assert "sancamilo://pedidos/estados" in uris

    estados = correr(lambda c: c.read_resource("sancamilo://pedidos/estados"))
    assert "BORRADOR" in getattr(estados.contents[0], "text", "")


def test_registrar_pedido_borrador_solo_crea_archivos_nuevos(tmp_path, monkeypatch):
    monkeypatch.setattr(srv, "RAIZ", tmp_path)
    args = {
        "puesto_id": "P12",
        "producto_id": "PRD-01",
        "cantidad": 2,
        "distrito": "Cercado",
        "alias_cliente": "CLI-ANON-01",
    }
    for _ in range(2):
        r = correr(lambda c: c.call_tool("registrar_pedido_borrador", args))
        assert not r.is_error

    archivos = sorted(f.name for f in (tmp_path / "pedidos_borrador").iterdir())
    assert archivos == ["PEDIDO-01.json", "PEDIDO-02.json"]
    contenido_1 = json.loads((tmp_path / "pedidos_borrador" / "PEDIDO-01.json").read_text(encoding="utf-8"))
    assert contenido_1["estado"] == "BORRADOR"


def test_registrar_pedido_borrador_rechaza_stock_insuficiente(tmp_path, monkeypatch):
    monkeypatch.setattr(srv, "RAIZ", tmp_path)
    r = correr(
        lambda c: c.call_tool(
            "registrar_pedido_borrador",
            {
                "puesto_id": "P12",
                "producto_id": "PRD-01",
                "cantidad": 99,
                "distrito": "Cercado",
                "alias_cliente": "CLI-ANON-01",
            },
        )
    )
    assert r.is_error is True
    assert "Stock insuficiente" in _texto(r)
    assert not (tmp_path / "pedidos_borrador").exists()


def test_prompts_devuelven_contenido_recibido():
    prompts = correr(lambda c: c.list_prompts()).prompts
    assert [p.name for p in prompts] == ["criterios_aceptacion", "oferta_del_dia"]

    r1 = correr(
        lambda c: c.get_prompt(
            "criterios_aceptacion",
            {"id_historia": "H-12", "historia": "Como cliente quiero ver frutas disponibles"},
        )
    )
    texto1 = getattr(r1.messages[0].content, "text", "")
    assert "H-12" in texto1
    assert "Como cliente quiero ver frutas disponibles" in texto1

    r2 = correr(
        lambda c: c.get_prompt(
            "oferta_del_dia",
            {"puesto_id": "P12", "notas_comerciante": "Manzana fresca en oferta hoy"},
        )
    )
    texto2 = getattr(r2.messages[0].content, "text", "")
    assert "P12" in texto2
    assert "Manzana fresca en oferta hoy" in texto2
