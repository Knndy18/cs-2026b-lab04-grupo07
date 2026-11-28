import asyncio
import concurrent.futures
import json
import os
import sys
import threading
from pathlib import Path
from typing import Dict, Optional, Set

from mcp import Client, StdioServerParameters

RAIZ = Path(__file__).resolve().parents[3]
ESPIA = RAIZ / "agentes" / "mcp" / "cliente" / "espia.py"
SERVIDOR = RAIZ / "agentes" / "mcp" / "servidor_mcp" / "sancamilo_mcp.py"
TRAZA_DEFECTO = RAIZ / "agentes" / "mcp" / "trazas" / "mcp_trafico.jsonl"


class HerramientasMCP:
    """Adaptador de herramientas MCP con la interfaz de Herramientas del Lab 10."""

    def __init__(
        self,
        servidor: Path | str = SERVIDOR,
        espia: Optional[Path | str] = ESPIA,
        traza_mcp: Path | str = TRAZA_DEFECTO,
        exponer_recursos: bool = True,
    ):
        self._servidor = str(servidor)
        self._espia = str(espia) if espia else None
        self._traza_mcp = str(traza_mcp)
        self._exponer_recursos = exponer_recursos
        self._tools: Dict[str, object] = {}
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._cola: Optional[asyncio.Queue] = None
        self._listo = threading.Event()
        self._error_inicio: Optional[BaseException] = None
        self._hilo: Optional[threading.Thread] = None

    def _parametros(self) -> StdioServerParameters:
        env = dict(os.environ)
        env["MCP_TRAZA_ARCHIVO"] = self._traza_mcp
        if self._espia:
            args = [self._espia, self._servidor, "--traza", self._traza_mcp]
        else:
            args = [self._servidor]
        return StdioServerParameters(command=sys.executable, args=args, env=env)

    async def _ciclo(self) -> None:
        self._loop = asyncio.get_running_loop()
        self._cola = asyncio.Queue()
        try:
            async with Client(self._parametros()) as cliente:
                res = await cliente.list_tools()
                self._tools = {t.name: t for t in res.tools}
                self._listo.set()
                while True:
                    item = await self._cola.get()
                    if item is None:
                        break
                    coro_fn, fut = item
                    try:
                        salida = await coro_fn(cliente)
                        fut.set_result(salida)
                    except BaseException as exc:
                        fut.set_exception(exc)
        except BaseException as exc:
            self._error_inicio = exc
            self._listo.set()

    def iniciar(self) -> "HerramientasMCP":
        self._hilo = threading.Thread(target=lambda: asyncio.run(self._ciclo()), daemon=True)
        self._hilo.start()
        self._listo.wait(timeout=30)
        if self._error_inicio is not None:
            raise self._error_inicio
        return self

    def cerrar(self) -> None:
        if self._loop and self._cola:
            self._loop.call_soon_threadsafe(self._cola.put_nowait, None)
        if self._hilo:
            self._hilo.join(timeout=5)

    def __enter__(self) -> "HerramientasMCP":
        return self.iniciar()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.cerrar()

    def _llamar(self, coro_fn):
        if not self._loop or not self._cola:
            raise RuntimeError("HerramientasMCP no iniciado")
        fut: concurrent.futures.Future = concurrent.futures.Future()
        self._loop.call_soon_threadsafe(self._cola.put_nowait, (coro_fn, fut))
        return fut.result(timeout=60)

    def catalogo(self) -> Dict[str, str]:
        cat = {
            n: (
                f"{t.description.strip()} Parámetros: "
                f"{json.dumps(t.input_schema.get('properties', {}), ensure_ascii=False)}"
            )
            for n, t in self._tools.items()
        }
        if self._exponer_recursos:
            cat["leer_recurso"] = (
                "Lee un recurso MCP por URI (por ejemplo sancamilo://pedidos/estados). Parámetros: {\"uri\": str}"
            )
        return cat

    def herramientas_de_escritura(self) -> Set[str]:
        """Deduce desde las anotaciones del servidor qué herramientas escriben."""
        return {
            n
            for n, t in self._tools.items()
            if not (t.annotations and t.annotations.read_only_hint)
        }

    def leer_recurso(self, uri: str) -> str:
        r = self._llamar(lambda c: c.read_resource(uri))
        return "\n".join(getattr(c, "text", "") for c in r.contents)

    def __getattr__(self, nombre: str):
        if nombre.startswith("_") or nombre not in self.__dict__.get("_tools", {}):
            raise AttributeError(nombre)

        def invocar(**args) -> str:
            r = self._llamar(lambda c: c.call_tool(nombre, args))
            if r.structured_content is not None:
                cuerpo = json.dumps(r.structured_content, ensure_ascii=False)
            else:
                cuerpo = " ".join(getattr(c, "text", "") for c in r.content)
            return ("ERROR: " if r.is_error else "") + cuerpo

        return invocar
