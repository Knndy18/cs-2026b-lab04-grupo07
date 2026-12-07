"""Compuertas de calidad para código asistido por IA: la IA propone, las compuertas verifican.
Uso:
    python calidad/verificar.py src.pedidos.liquidacion
    python calidad/verificar.py src.pedidos.reportes
(código de salida 1 si alguna compuerta falla)
"""
import ast
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
APROBADAS = {
    linea.strip()
    for linea in (RAIZ / "calidad/dependencias_aprobadas.txt").read_text(encoding="utf-8").splitlines()
    if linea.strip() and not linea.startswith("#")
}
UMBRAL_COBERTURA = 85
RANGOS = "ABCDEF"


def correr(cmd, **kw):
    return subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True, **kw)


def _ruta_pruebas_para(modulo: str) -> str:
    """Determina el archivo de pruebas asociado al módulo auditado."""
    if modulo.endswith("liquidacion"):
        return "tests/test_issue_03_redondeo.py"
    if modulo.endswith("comisiones"):
        return "tests/test_issue_01_comision.py"
    if modulo.endswith("catalogo"):
        return "tests/test_issue_02_catalogo.py"
    if modulo.endswith("estados"):
        return "tests/tests/test_estados_eventos.py"
    return "tests/test_exportar_ventas.py"


def g_dependencias(archivo: pathlib.Path):
    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    usados = {
        (n.module if isinstance(n, ast.ImportFrom) else a.name).split(".")[0]
        for n in ast.walk(arbol)
        if isinstance(n, (ast.Import, ast.ImportFrom))
        for a in (n.names if isinstance(n, ast.Import) else [n])
        if getattr(n, "module", 1)
    }
    malos = sorted(u for u in usados if u not in APROBADAS)
    return not malos, f"no aprobadas: {', '.join(malos)}" if malos else f"{len(usados)} importaciones aprobadas"


def g_pruebas(modulo: str, archivo: pathlib.Path):
    rel = archivo.relative_to(RAIZ)
    ruta_test = _ruta_pruebas_para(modulo)
    (RAIZ / "trazas").mkdir(parents=True, exist_ok=True)
    r = correr(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "--no-header",
            "-p",
            "no:cacheprovider",
            ruta_test,
            f"--cov={rel.parent.as_posix()}",
            "--cov-report=json:trazas/.cov.json",
        ],
        env={
            **os.environ,
            "MODULO": modulo,
            "PYTHONPATH": os.pathsep.join([str(RAIZ), str(RAIZ / "src")]),
        },
    )
    resumen = (r.stdout.strip().splitlines() or ["?"])[-1]
    pasadas = int(m.group(1)) if (m := re.search(r"(\d+) passed", resumen)) else 0
    fallidas = int(m.group(1)) if (m := re.search(r"(\d+) (failed|error)", resumen)) else 0
    cov = 0.0
    try:
        datos = json.loads((RAIZ / "trazas/.cov.json").read_text(encoding="utf-8"))["files"]
        cov = next((v["summary"]["percent_covered"] for k, v in datos.items() if k.endswith(rel.name)), 0.0)
    except (OSError, KeyError, StopIteration):
        pass
    ok_p = fallidas == 0 and pasadas > 0
    return (
        ok_p,
        f"{pasadas} pasan, {fallidas} fallan" + ("" if pasadas or fallidas else f" ({resumen[:60]})"),
        pasadas,
        fallidas,
    ), (cov >= UMBRAL_COBERTURA, f"{cov:.0f} % (mínimo {UMBRAL_COBERTURA} %)", cov)


def g_ruff(archivo: pathlib.Path):
    r = correr([sys.executable, "-m", "ruff", "check", "--output-format=json", str(archivo)])
    n = len(json.loads(r.stdout or "[]"))
    return n == 0, f"{n} hallazgo(s)", n


def g_bandit(archivo: pathlib.Path):
    r = correr([sys.executable, "-m", "bandit", "-q", "-f", "json", str(archivo)])
    res = json.loads(r.stdout or "{}").get("results", [])
    detalle = ", ".join(sorted({f"{x['test_id']} ({x['issue_severity']})" for x in res}))
    return not res, (detalle or "sin hallazgos"), len(res)


def g_radon(archivo: pathlib.Path):
    r = correr([sys.executable, "-m", "radon", "cc", "-j", str(archivo)])
    bloques = next(iter(json.loads(r.stdout or "{}").values()), [])
    peor = max((b["rank"] for b in bloques), default="A", key=RANGOS.index)
    cc = max((b["complexity"] for b in bloques), default=0)
    return RANGOS.index(peor) <= 1, f"máximo {peor} (CC={cc})", cc


def g_secretos(archivo: pathlib.Path):
    t = archivo.read_text(encoding="utf-8")
    hallados = re.findall(r"(sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|(?i:api[_-]?key|password)\s*=\s*['\"][^'\"]+)", t)
    return not hallados, f"{len(hallados)} posible(s) secreto(s)"


def g_arquitectura(archivo: pathlib.Path, modulo: str):
    """Compuerta 8 (Lab 08): prohíbe importar legado (antes), pagos o externos y valida FF-03."""
    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    restringidos = {"antes", "pagos", "externos"}
    actual = modulo.split(".")[-1]
    cruces = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            candidatos = [alias.name for alias in nodo.names]
        elif isinstance(nodo, ast.ImportFrom):
            base = nodo.module or ""
            candidatos = [f"{base}.{alias.name}" if base else alias.name for alias in nodo.names]
        else:
            continue
        for ruta in candidatos:
            partes = [p for p in ruta.split(".") if p and p not in {"src", "pedidos"}]
            prohibido = next((p for p in partes if p in restringidos), None)
            if prohibido and actual != prohibido:
                cruces.add(ruta)
    if cruces:
        return False, f"cruces prohibidos: {', '.join(sorted(cruces))}", len(cruces)
    if modulo == "src.pedidos.reportes" and (RAIZ / ".importlinter").exists():
        cmd = (
            "import sys; from importlinter.cli import lint_imports_command; "
            "sys.exit(lint_imports_command(['--contract=reportes'], standalone_mode=False))"
        )
        r = correr([sys.executable, "-c", cmd], env={**os.environ, "PYTHONPATH": str(RAIZ / "src")})
        if r.returncode != 0:
            return False, "contrato FF-03 incumplido (import-linter)", 1
        return True, "contrato FF-03 cumplido (0 cruces prohibidos)", 0
    return True, "sin cruces prohibidos (AST)", 0


def verificar(modulo: str) -> bool:
    spec = importlib.util.find_spec(modulo)
    archivo = pathlib.Path(spec.origin) if spec and spec.origin else None
    if archivo is None:
        sys.exit(f"No existe el módulo {modulo}")
    pruebas, cobertura = g_pruebas(modulo, archivo)
    compuertas = {
        "Dependencias aprobadas": g_dependencias(archivo),
        "Pruebas": pruebas,
        "Cobertura": cobertura,
        "Ruff (estilo y errores)": g_ruff(archivo),
        "Bandit (seguridad)": g_bandit(archivo),
        "Radon (complejidad)": g_radon(archivo),
        "Secretos en el código": g_secretos(archivo),
        "Frontera arquitectónica": g_arquitectura(archivo, modulo),
    }
    print(f"\nCompuertas de calidad · {modulo}")
    for nombre, (ok, detalle, *_) in compuertas.items():
        print(f"  [{'PASA' if ok else 'FALLA'}] {nombre:<24} {detalle}")
    aprobadas = sum(ok for ok, *_ in compuertas.values())
    print(f"  Resultado: {aprobadas}/{len(compuertas)} compuertas aprobadas")
    (RAIZ / "trazas").mkdir(parents=True, exist_ok=True)
    salida = RAIZ / "trazas" / f"calidad_{modulo.split('.')[-1]}.json"
    salida.write_text(
        json.dumps(
            {
                k: {"ok": v[0], "detalle": v[1], "valor": v[2] if len(v) > 2 else None}
                for k, v in compuertas.items()
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    return aprobadas == len(compuertas)


if __name__ == "__main__":
    sys.path.insert(0, str(RAIZ))
    sys.path.insert(0, str(RAIZ / "src"))
    if len(sys.argv) < 2:
        sys.exit("Uso: python calidad/verificar.py <modulo>")
    sys.exit(0 if verificar(sys.argv[1]) else 1)