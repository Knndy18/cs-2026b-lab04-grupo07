import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from agentes.agente.modelo import ModeloGrabado
from agentes.agente.nucleo import Agente
from agentes.agente.politica import Politica
from agentes.mcp.agente.herramientas_mcp import HerramientasMCP


def test_politica_requieren_aprobacion_bloquea_y_aprueba(monkeypatch):
    politica = Politica(
        herramientas_permitidas={"buscar_producto", "registrar_pedido_borrador"},
        requieren_aprobacion={"registrar_pedido_borrador"},
    )
    assert politica.evaluar("buscar_producto", {"puesto_id": "P12"}, paso=1).permitido

    monkeypatch.setattr("builtins.input", lambda _: "n")
    denegado = politica.evaluar("registrar_pedido_borrador", {"puesto_id": "P12"}, paso=2)
    assert not denegado.permitido

    monkeypatch.setattr("builtins.input", lambda _: "s")
    aprobado = politica.evaluar("registrar_pedido_borrador", {"puesto_id": "P12"}, paso=3)
    assert aprobado.permitido


def test_herramientas_mcp_adaptador_y_espia(tmp_path):
    traza_mcp = tmp_path / "trafico.jsonl"
    traza_agente = tmp_path / "agente.jsonl"

    with HerramientasMCP(traza_mcp=traza_mcp) as h:
        cat = h.catalogo()
        assert "liquidar_ventas_puesto" in cat
        assert "leer_recurso" in cat
        assert h.herramientas_de_escritura() == {"registrar_pedido_borrador"}

        err = h.pedidos_por_puesto(puesto_id="P12", estado="ENVIADO")
        assert err.startswith("ERROR:")

        liq = json.loads(h.liquidar_ventas_puesto(puesto_id="P12"))
        assert liq["total_neto"] == 28.95

        modelo = ModeloGrabado([
            {"pensamiento": "Liquido P12", "accion": "liquidar_ventas_puesto", "args": {"puesto_id": "P12"}},
            {"pensamiento": "Listo", "final": "Liquidación verificada"},
        ])
        politica = Politica(
            herramientas_permitidas=set(cat.keys()),
            requieren_aprobacion=h.herramientas_de_escritura(),
        )
        agente = Agente(
            rol="analista",
            modelo=modelo,
            herramientas=h,
            politica=politica,
            objetivo="Liquidar P12",
            traza_archivo=str(traza_agente),
        )
        assert agente.ejecutar() == "Liquidación verificada"

    lineas = [json.loads(l) for l in traza_mcp.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(lineas) >= 6
    assert any(e["mensaje"].get("method") == "tools/call" for e in lineas if isinstance(e["mensaje"], dict))
