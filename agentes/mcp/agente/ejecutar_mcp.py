import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RAIZ = Path(__file__).resolve().parents[3]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from agentes.agente.modelo import ModeloGrabado, ModeloInteractivo
from agentes.agente.nucleo import Agente
from agentes.agente.politica import Politica
from agentes.mcp.agente.herramientas_mcp import HerramientasMCP

OBJETIVO_DEFECTO = (
    "Consulta los estados de pedido, busca manzanas disponibles en el puesto P12, "
    "revisa los pedidos PAGADO y la liquidación del puesto P12, y registra un pedido "
    "en borrador de 2 unidades de PRD-01 para Cercado con alias CLI-ANON-10."
)
TRAYECTORIA_DEFECTO = RAIZ / "agentes" / "mcp" / "trayectorias" / "consulta_puesto_p12.json"
TRAZA_AGENTE_DEFECTO = RAIZ / "agentes" / "mcp" / "trazas" / "agente_mcp.jsonl"
TRAZA_MCP_DEFECTO = RAIZ / "agentes" / "mcp" / "trazas" / "mcp_trafico.jsonl"


def ejecutar(interactivo: bool = False, objetivo: str = OBJETIVO_DEFECTO) -> str:
    with HerramientasMCP(traza_mcp=TRAZA_MCP_DEFECTO) as h:
        catalogo = h.catalogo()
        escrituras = h.herramientas_de_escritura()
        politica = Politica(
            herramientas_permitidas=set(catalogo.keys()),
            requieren_aprobacion=escrituras,
            max_pasos=12,
        )
        modelo = (
            ModeloInteractivo(grabador_archivo=TRAYECTORIA_DEFECTO)
            if interactivo
            else ModeloGrabado(TRAYECTORIA_DEFECTO)
        )
        prompt_inicial = f"{objetivo}\nHerramientas disponibles: {json.dumps(catalogo, ensure_ascii=False)}"
        agente = Agente(
            rol="analista_mcp",
            modelo=modelo,
            herramientas=h,
            politica=politica,
            objetivo=prompt_inicial,
            traza_archivo=str(TRAZA_AGENTE_DEFECTO),
        )
        return agente.ejecutar()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Agente Lab 10 conectado al servidor MCP")
    parser.add_argument("--interactivo", action="store_true", help="Usar ModeloInteractivo")
    parser.add_argument("--objetivo", default=OBJETIVO_DEFECTO)
    args = parser.parse_args()
    print(ejecutar(interactivo=args.interactivo, objetivo=args.objetivo))
