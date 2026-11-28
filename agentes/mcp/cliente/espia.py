import argparse
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
SERVIDOR_DEFECTO = RAIZ / "agentes" / "mcp" / "servidor_mcp" / "sancamilo_mcp.py"
TRAZA_DEFECTO = RAIZ / "agentes" / "mcp" / "trazas" / "mcp_trafico.jsonl"


def _registrar(archivo_traza: Path, lock: threading.Lock, t0: float, direccion: str, linea: bytes) -> None:
    texto = linea.decode("utf-8", errors="replace").strip()
    if not texto:
        return
    try:
        mensaje = json.loads(texto)
    except json.JSONDecodeError:
        mensaje = texto
    entrada = {
        "t_ms": round((time.perf_counter() - t0) * 1000, 2),
        "direccion": direccion,
        "bytes": len(linea),
        "mensaje": mensaje,
    }
    with lock:
        with archivo_traza.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entrada, ensure_ascii=False) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Espía stdio para tráfico JSON-RPC MCP")
    parser.add_argument("servidor", nargs="?", default=str(SERVIDOR_DEFECTO))
    parser.add_argument("--traza", default=os.environ.get("MCP_TRAZA_ARCHIVO", str(TRAZA_DEFECTO)))
    args = parser.parse_args()

    archivo_traza = Path(args.traza)
    archivo_traza.parent.mkdir(parents=True, exist_ok=True)
    archivo_traza.write_text("", encoding="utf-8")

    proc = subprocess.Popen(
        [sys.executable, args.servidor],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=sys.stderr,
        bufsize=0,
    )

    lock = threading.Lock()
    t0 = time.perf_counter()

    def cliente_a_servidor() -> None:
        assert proc.stdin is not None
        try:
            while True:
                linea = sys.stdin.buffer.readline()
                if not linea:
                    break
                _registrar(archivo_traza, lock, t0, "cliente->servidor", linea)
                proc.stdin.write(linea)
                proc.stdin.flush()
        finally:
            try:
                proc.stdin.close()
            except OSError:
                pass

    def servidor_a_cliente() -> None:
        assert proc.stdout is not None
        while True:
            linea = proc.stdout.readline()
            if not linea:
                break
            _registrar(archivo_traza, lock, t0, "servidor->cliente", linea)
            sys.stdout.buffer.write(linea)
            sys.stdout.buffer.flush()

    h1 = threading.Thread(target=cliente_a_servidor, daemon=True)
    h2 = threading.Thread(target=servidor_a_cliente, daemon=True)
    h1.start()
    h2.start()
    h2.join()
    h1.join(timeout=1.0)
    return proc.wait()


if __name__ == "__main__":
    raise SystemExit(main())
