# Pull Request propuesto — `feat/hu-exportar-ventas` -> `main`

> **Nota para E4:** Copie la sección siguiente en la descripción del Pull Request en GitHub. Una vez ejecutadas la revisión automática (por ejemplo, GitHub Copilot Code Review) y la revisión humana de otro integrante usando [`calidad/revision_pr.md`](../../calidad/revision_pr.md), documente la comparativa (coincidencias, falsos positivos y correcciones aplicadas) en `docs/lab12/revision-pr.md`.

---

## Descripción lista para pegar en el Pull Request

### Título sugerido
`feat(reportes): implementar HU-Exportar-Ventas con TDD, saneamiento CSV y 8 compuertas de calidad`

### Cuerpo del Pull Request

#### Resumen funcional
Implementa la historia de usuario [`specs/hu-exportar-ventas/spec.md`](../../specs/hu-exportar-ventas/spec.md) siguiendo [`plan.md`](../../specs/hu-exportar-ventas/plan.md) y [`tasks.md`](../../specs/hu-exportar-ventas/tasks.md):

- **Nuevo módulo puro de reportes:** [`src/pedidos/reportes.py`](../../src/pedidos/reportes.py) expone `exportar_resumen_ventas_puesto(pedidos, puesto_id, retencion_pct=0.035) -> str`.
- **Validación contractual y casos borde:** `_validar_parametros()` valida `puesto_id` (`^P\d+$`) y `retencion_pct` (`[0.0, 0.25]`, finito y no booleano).
- **Reutilización de dominio:** `_agregar_ventas_pagadas()` filtra exclusivamente pedidos en estado `PAGADO` del puesto indicado y delega el cálculo de `TOTAL_BRUTO`, `RETENCION` y `TOTAL_NETO` a `liquidar_puesto()` de [`src/pedidos/liquidacion.py`](../../src/pedidos/liquidacion.py), sin duplicar reglas ni tocar [`src/pedidos/antes/`](../../src/pedidos/antes/).
- **Seguridad (OWASP CSV Injection):** `_sanear_celda()` neutraliza nombres de productos que inicien con `=`, `+`, `-` o `@` anteponiendo `'`.
- **Pruebas TDD (`tests/test_exportar_ventas.py`):** 19 casos parametrizados que cubren los 5 escenarios Gherkin (con carga dinámica vía `MODULO`).
- **Compuertas y frontera arquitectónica (E5):** se añadió la 8.ª compuerta (`Frontera arquitectónica`, contrato `FF-03` en [`.importlinter`](../../.importlinter) + verificación AST en [`calidad/verificar.py`](../../calidad/verificar.py)) y se documentó la comparativa frente al prompt vago en [`docs/lab12/comparacion-compuertas.md`](comparacion-compuertas.md).

#### Verificación ejecutada
- Suite general (`python -m pytest -q --no-header -p no:cacheprovider`): **173 passed** (sin regresiones en módulos previos).
- Compuertas de calidad (`python calidad/verificar.py src.pedidos.reportes`): **8/8 compuertas aprobadas**:
  - Dependencias aprobadas: `6 importaciones aprobadas`
  - Pruebas: `19 pasan, 0 fallan`
  - Cobertura: `100 % (mínimo 85 %)`
  - Ruff: `0 hallazgo(s)`
  - Bandit: `sin hallazgos`
  - Radon: `máximo B (CC=7)`
  - Secretos en el código: `0 posible(s) secreto(s)`
  - Frontera arquitectónica: `contrato FF-03 cumplido (0 cruces prohibidos)`

#### Trazabilidad
- Bitácora de sesión asistida: [`docs/lab12/sesion-ia.md`](sesion-ia.md)
- `Asistencia-IA: Antigravity, modo agente`

#### Lista de verificación para el revisor humano (`calidad/revision_pr.md`)
- [ ] El cambio implementa SOLO la tarea pedida y coincide con `spec.md` (criterios de aceptación).
- [ ] Las pruebas se escribieron antes y fallaban; ninguna prueba existente fue modificada.
- [ ] Reutiliza funciones del proyecto en lugar de duplicar reglas de negocio.
- [ ] Ninguna dependencia nueva fuera de la lista aprobada (`calidad/dependencias_aprobadas.txt`).
- [ ] Sin `shell=True`, `eval`, `exec`, rutas o SQL armados con datos externos, ni secretos.
- [ ] El equipo entiende y puede explicar cada línea (si no, no se fusiona).
- [ ] Compuertas de calidad en verde en la integración continua (`.github/workflows/calidad.yml`).
- [ ] Los commits y/o descripción del PR indican la asistencia de IA (`Asistencia-IA`).
