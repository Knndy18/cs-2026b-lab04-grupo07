# Cuestionario — Laboratorio 12 (Preguntas 4, 5 y 6)

**Proyecto:** San Camilo en Línea (`cs-2026b-lab04-grupo07`)

---

## Pregunta 4. ¿Por qué escribir las pruebas antes mejora el código que genera la IA? Use un ejemplo de su E3.

Escribir primero las pruebas en rojo transforma una descripción en lenguaje natural —inherentemente ambigua— en un **contrato ejecutable y verificable por máquina** antes de que el modelo genere implementación. Según Beck (2002), el ciclo *rojo-verde-refactorización* obliga a precisar entradas, salidas exactas y condiciones de error desde la perspectiva del consumidor; aplicado al desarrollo asistido por IA, elimina el margen para que el agente invente formatos, omita casos borde o reimplemente reglas existentes por aproximación estadística. Además, restringe el alcance del cambio: con las pruebas ya definidas, el asistente produce únicamente el código mínimo necesario para hacerlas pasar y evita funciones accesorias no solicitadas.

**Ejemplo observado en E3 (`HU-Exportar-Ventas`):**
En la tarea **T1** se creó [`tests/test_exportar_ventas.py`](../../tests/test_exportar_ventas.py) (19 casos parametrizados) y se verificó su fallo inicial en rojo (`19 failed`, `ModuleNotFoundError: No module named 'src.pedidos.reportes'`). Posteriormente, durante el desarrollo incremental, esa suite fijó con exactitud tres aspectos que un asistente suele pasar por alto cuando no tiene pruebas previas:
1. En **T2**, al no existir todavía saneamiento CSV ni integración con `liquidar_puesto()`, `pytest` aprobó los 13 casos de filtrado/validación y aisló exactamente **6 fallos** correspondientes a liquidación neta y neutralización de fórmulas.
2. En el escenario de seguridad de [`spec.md`](../../specs/hu-exportar-ventas/spec.md), las pruebas parametrizadas contra `=HYPERLINK("http://malicioso.invalid")`, `+51 999`, `-1+1` y `@SUMA(A1)` exigieron preservar literalmente el apóstrofo inicial `'`, el delimitador `;`, el orden descendente por venta (desempate alfabético) y el mensaje contractual exacto `"0.0 y 0.25"` en `ValueError` cuando `retencion_pct` es booleano, `NaN`, `inf` o está fuera de `[0.0, 0.25]`.
3. En **T3**, la implementación final [`src/pedidos/reportes.py`](../../src/pedidos/reportes.py) pasó `19/19` casos y `173/173` en la suite completa con `100 %` de cobertura. En contraste, el borrador `borrador_ia.exportar_v1` del experimento E5 —donde `ruff`, `bandit`, `radon` e `import-linter` reportaron **0 hallazgos**— falló **9/19 pruebas** precisamente por omitir el saneamiento anti-inyección OWASP y el rango contractual exacto.

---

## Pregunta 5. ¿Qué es el *slopsquatting* y qué compuerta lo detecta en su proyecto?

El ***slopsquatting*** es una amenaza de seguridad de la cadena de suministro (*supply chain*) descrita por Spracklen et al. (2025): ocurre cuando un LLM alucina de forma recurrente nombres de paquetes inexistentes al generar código (por ejemplo, `pandas_csv_helper`) y un atacante registra deliberadamente ese nombre ficticio en repositorios públicos como PyPI o npm con código malicioso. Si un desarrollador o un flujo automático instala la dependencia sugerida sin verificar su autenticidad, termina ejecutando código arbitrario del atacante en su entorno local o de integración continua.

**Compuerta que lo detecta en el proyecto:**
En San Camilo en Línea lo detecta de forma temprana —antes incluso de instalar o ejecutar código de terceros— la compuerta **1. `Dependencias aprobadas`** implementada en `g_dependencias()` dentro de [`calidad/verificar.py`](../../calidad/verificar.py):
- Utiliza el módulo estándar `ast` para extraer estáticamente todas las importaciones (`import` y `from ... import ...`) del módulo auditado y verifica cada raíz de paquete contra la lista blanca explícita [`calidad/dependencias_aprobadas.txt`](../../calidad/dependencias_aprobadas.txt).
- Cualquier paquete alucinado o no autorizado detiene de inmediato la verificación (`exit 1`) tanto localmente como en GitHub Actions ([`.github/workflows/calidad.yml`](../../.github/workflows/calidad.yml)).
- Durante el proyecto se comprobó su rigor en dos frentes: primero bloqueando módulos no enlistados en `borrador_ia.exportar_v0` (`[FALLA] Dependencias aprobadas: no aprobadas: pickle, subprocess`), y segundo exigiendo evitar incluso `from __future__ import annotations` en `src/pedidos/reportes.py` porque `__future__` tampoco figura en la lista blanca. Esta verificación estática se complementa con la revisión humana de paquetes en [`calidad/revision_pr.md`](../../calidad/revision_pr.md) (*"Ninguna dependencia nueva fuera de la lista aprobada — ¿existe realmente el paquete?"*).

---

## Pregunta 6. En el ejemplo resuelto, la compuerta de complejidad pasó en el borrador defectuoso. ¿Qué enseña eso sobre las compuertas?

El hecho de que un borrador defectuoso apruebe una compuerta individual —como ocurrió con Radon en el ejemplo de la guía (`CC=8`, rango `B`), e incluso de forma más marcada en nuestro experimento E5 con **`borrador_ia.exportar_v1`**, que aprobó **7 de 8 compuertas** (`Ruff 0`, `Bandit sin hallazgos`, `Radon máximo B CC=8`, `Cobertura 100 %`, `Dependencias aprobadas`, `Secretos 0` y `Frontera arquitectónica`), pero siguió fallando **9 de 19 pruebas funcionales y de seguridad**— enseña tres principios fundamentales de aseguramiento de calidad:

1. **Ninguna métrica estática individual mide corrección funcional ni semántica de seguridad:** `radon` mide complejidad estructural del grafo de flujo, `ruff` verifica estilo/linting y `bandit` busca patrones sintácticos peligrosos conocidos (como `shell=True` o `pickle`), pero ninguno conoce las reglas de negocio del dominio ni amenazas contextuales como la inyección de fórmulas CSV (OWASP) en celdas exportadas para Excel o el rechazo de booleanos en `retencion_pct`.
2. **Las compuertas deben diseñarse como defensa en profundidad ortogonal:** cada compuerta cubre una dimensión distinta (dependencias contra *slopsquatting*, pruebas contra incumplimientos contractuales y de borde, cobertura contra ramas muertas, Bandit/Ruff contra primitivas inseguras, Radon contra deuda técnica por anidamiento y la 8.ª compuerta `g_arquitectura` con `.importlinter` contra violaciones de límites del monolito modular).
3. **La automatización no reemplaza el criterio del equipo:** incluso tras superar 8/8 compuertas automatizadas, los análisis estáticos pueden pasar por alto requisitos implícitos o duplicación sutil si las pruebas no los codificaron; por ello la regla del proyecto combina la cadena completa de CI con revisión humana obligatoria bajo [`calidad/revision_pr.md`](../../calidad/revision_pr.md) antes de fusionar al repositorio principal.

---

## Referencias

- Beck, K. (2002). *Test-driven development: By example*. Addison-Wesley.
- OWASP Foundation. (s. f.). *CSV injection*. https://owasp.org/www-community/attacks/CSV_Injection
- Pearce, H., Ahmad, B., Tan, B., Dolan-Gavitt, B., & Karri, R. (2022). Asleep at the keyboard? Assessing the security of GitHub Copilot's code contributions. *IEEE Symposium on Security and Privacy*, 754–768.
- Spracklen, J., Wijewickrama, R., Sakib, A. H. M. N., Maiti, A., Viswanath, B., & Jadliwala, M. (2025). We have a package for you! A comprehensive analysis of package hallucinations by code generating LLMs. *USENIX Security Symposium*.
