# Experimento E5 — Comparación de Compuertas de Calidad

**Proyecto:** San Camilo en Línea (`cs-2026b-lab04-grupo07`)  
**Script de verificación:** `calidad/verificar.py` (8 compuertas)  
**Ramas comparadas:** `temp/lab12-prompt-vago` (descartable, borrador sin especificación) vs. `feat/hu-exportar-ventas` (flujo SDD + TDD)

---

## 1. Diseño del experimento

Para medir empíricamente cuánto aporta el trabajo guiado por especificación (`AGENTS.md`, `specs/hu-exportar-ventas/spec.md`, `plan.md`, `tasks.md`) frente a un prompt genérico sin contexto arquitectónico ni de seguridad, se evaluaron tres implementaciones contra la misma suite de contrato (`tests/test_exportar_ventas.py`) y las 8 compuertas de `calidad/verificar.py`:

1. **`borrador_ia.exportar_v0` (prompt vago en `temp/lab12-prompt-vago`):** código generado a partir de una instrucción mínima (*"Genera exportar_resumen_ventas_puesto para el Mercado San Camilo en Python que devuelva CSV"*), sin reglas de dominio, sin lista blanca de dependencias ni restricciones de frontera.
2. **`borrador_ia.exportar_v1` (corrección parcial):** limpieza manual de estilo, complejidad, dependencias y fronteras estáticas, pero sin aplicar el criterio de seguridad OWASP CSV Injection ni los mensajes contractuales exactos de `spec.md`.
3. **`src.pedidos.reportes` (implementación final SDD + TDD en `feat/hu-exportar-ventas`):** construida tarea por tarea (`T1`–`T4`) reutilizando `liquidar_puesto()`, validando parámetros y aplicando `_sanear_celda()`.

---

## 2. Octava compuerta agregada (`Frontera arquitectónica`, Lab 08)

Se incorporó la octava compuerta en `calidad/verificar.py` (`g_arquitectura`) respaldada por el contrato `FF-03` en `.importlinter`:

- **Contrato `.importlinter` (`[importlinter:contract:reportes]`):** prohíbe que `pedidos.reportes` importe `pedidos.pagos` o `pedidos.externos`.
- **Verificación AST + `import-linter` en `calidad/verificar.py`:** inspecciona todo árbol de importaciones (`import` y `from ... import ...`) para bloquear cruces hacia código legado (`antes`), pasarelas de pago (`pagos`) o SDKs externos (`externos`), y ejecuta `lint_imports_command(['--contract=reportes'])` sobre `src.pedidos.reportes`.
- **Integración en CI y reglas:** se añadió `import-linter` en `.github/workflows/calidad.yml` y se actualizó la documentación de compuertas en `AGENTS.md`.

---

## 3. Resultados medidos por compuerta

| Compuerta | `v0` (prompt vago) | `v1` (corrección parcial) | Final (`src.pedidos.reportes`) |
| :--- | :--- | :--- | :--- |
| **1. Dependencias aprobadas** | **FALLA** (`no aprobadas: pickle, subprocess`) | **PASA** (`6 importaciones aprobadas`) | **PASA** (`6 importaciones aprobadas`) |
| **2. Pruebas** | **FALLA** (`0 pasan, 19 fallan`) | **FALLA** (`10 pasan, 9 fallan`) | **PASA** (`19 pasan, 0 fallan`) |
| **3. Cobertura (>= 85 %)** | **FALLA** (`82 %`) | **PASA** (`100 %`) | **PASA** (`100 %`) |
| **4. Ruff (estilo y seguridad `S`)** | **FALLA** (`5 hallazgo(s)`) | **PASA** (`0 hallazgo(s)`) | **PASA** (`0 hallazgo(s)`) |
| **5. Bandit (seguridad)** | **FALLA** (`B403, B404, B602, B607`) | **PASA** (`sin hallazgos`) | **PASA** (`sin hallazgos`) |
| **6. Radon (complejidad <= B)** | **FALLA** (`máximo C (CC=16)`) | **PASA** (`máximo B (CC=8)`) | **PASA** (`máximo B (CC=7)`) |
| **7. Secretos en el código** | **PASA** (`0 posible(s) secreto(s)`) | **PASA** (`0 posible(s) secreto(s)`) | **PASA** (`0 posible(s) secreto(s)`) |
| **8. Frontera arquitectónica (Lab 08)** | **FALLA** (`cruces prohibidos: src.pedidos.pagos`) | **PASA** (`sin cruces prohibidos (AST)`) | **PASA** (`contrato FF-03 cumplido`) |
| **Total aprobado** | **1 / 8** | **7 / 8** | **8 / 8** |

Trazas JSON reales de respaldo:
- [`trazas/calidad_exportar_v0.json`](../../trazas/calidad_exportar_v0.json)
- [`trazas/calidad_exportar_v1.json`](../../trazas/calidad_exportar_v1.json)
- [`trazas/calidad_reportes.json`](../../trazas/calidad_reportes.json)

![Comparación visual de compuertas entre prompt vago y flujo SDD+TDD](figuras/compuertas-comparacion.png)

Script reproducible de generación: [`docs/lab12/generar_grafico_compuertas.py`](generar_grafico_compuertas.py).

---

## 4. Hallazgos técnicos clave

1. **Los defectos del prompt vago son estructurales, no solo sintácticos:** `exportar_v0` obtuvo `1/8` compuertas porque inventó dependencias fuera de lista blanca (`pickle`, `subprocess`), expuso ejecución de shell (`B602`), alcanzó complejidad ciclomática `C (CC=16)`, cruzó la frontera hacia `src.pedidos.pagos`, duplicó cálculos de retención (`0.05` en lugar de reutilizar `liquidar_puesto`) y dejó código muerto que redujo cobertura a `82 %`.
2. **Las herramientas estáticas solas no garantizan seguridad de dominio (`v1`):** `exportar_v1` pasó `7/8` compuertas con **0 hallazgos** en `ruff`, `bandit` y `import-linter`, pero siguió fallando **9 de 19 pruebas** porque no saneó fórmulas CSV (`=HYPERLINK(...)`, `+51 999`, `-1+1`, `@SUMA(A1)`) ni respetó el contrato exacto de validación de `retencion_pct` (`0.0 y 0.25`).
3. **Valor real de la 8.ª compuerta:** al probar `exportar_v0` inicialmente, se detectó que una inspección AST ingenua pasaba por alto la forma `from src.pedidos import pagos`; corregir `g_arquitectura` para resolver `base + alias` permitió bloquear efectivamente la importación cruzada antes del merge.
