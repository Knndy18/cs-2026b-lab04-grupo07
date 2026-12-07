# Tareas de Implementación: HU-Exportar-Ventas

- [ ] **T1 — Pruebas de aceptación y seguridad en rojo (`tests/test_exportar_ventas.py`):**
  Crear la suite de pruebas parametrizadas cubriendo los 5 escenarios de `spec.md` (ordenamiento por mayor venta, filtrado de estados distintos de `PAGADO` y otros puestos, saneamiento contra inyección de fórmulas `= + - @`, puesto sin ventas y validación de `puesto_id` y `retencion_pct`). Ejecutar `pytest tests/test_exportar_ventas.py` y confirmar fallo en rojo.
  *Commit:* `T1: pruebas de aceptacion y seguridad para exportar ventas en rojo`

- [ ] **T2 — Validación de parámetros, filtrado de pedidos pagados y agregación por producto:**
  Implementar en `src/pedidos/reportes.py` la validación de `puesto_id` (`^P\d+$`) y `retencion_pct` (`[0.0, 0.25]`), junto con el filtrado de pedidos `"PAGADO"` y agregación ordenada de productos del puesto.
  *Commit:* `T2: validacion de entradas y agregacion de ventas pagadas por puesto`

- [ ] **T3 — Integración con `liquidar_puesto` y serialización CSV segura contra inyección de fórmulas:**
  Conectar `liquidar_puesto()` de `src/pedidos/liquidacion.py` para calcular `TOTAL_BRUTO`, `RETENCION` y `TOTAL_NETO`, e implementar `_sanear_celda()` para neutralizar prefijos `=`, `+`, `-` y `@`. Verificar que pasen todas las pruebas en verde.
  *Commit:* `T3: liquidacion neta y saneamiento anti-inyeccion CSV en reportes`

- [ ] **T4 — Verificación integral de compuertas de calidad y pruebas de regresión:**
  Ejecutar `python calidad/verificar.py src.pedidos.reportes` y la suite completa `python -m pytest -q`, confirmando 7/7 compuertas en verde (`ruff`, `bandit`, `radon`, cobertura $\ge 85\%$, dependencias aprobadas y sin secretos).
  *Commit:* `T4: verificacion de compuertas de calidad en verde para reportes`