# Plan Técnico: Exportar el resumen de ventas de un puesto

## 1. Arquitectura y ubicación
* **Módulo nuevo:** `src/pedidos/reportes.py`, integrado dentro del paquete de dominio `src/pedidos/` conforme al diseño modular (ADR-001 / Lab 08).
* **Aislamiento de dependencias:** `src/pedidos/reportes.py` solo puede importar módulos de la biblioteca estándar (`csv`, `io`, `math`, `re`, `typing`) y la función de dominio `liquidar_puesto` desde `src.pedidos.liquidacion`. Tiene prohibido importar de `src.pedidos.antes`, `src.pedidos.externos` o `src.pedidos.pagos`.

## 2. Diseño de funciones y reutilización
1. **Firma pública principal:**
   ```python
   def exportar_resumen_ventas_puesto(
       pedidos: Iterable[object],
       puesto_id: str,
       retencion_pct: float = 0.035,
   ) -> str:
   ```
2. **Validación de entrada:**
   * Validar `puesto_id` con expresión regular `^P\d+$` (tras limpiar espacios); si no cumple, lanzar `ValueError`.
   * Validar que `retencion_pct` sea un número finito (`math.isfinite`) dentro de `[0.0, 0.25]`; si no cumple, lanzar `ValueError`.
3. **Filtrado y agregación:**
   * Procesar únicamente pedidos con `getattr(pedido, "estado", None) == "PAGADO"`.
   * Recorrer `pedido.lineas` y filtrar aquellas donde `linea.puesto_id == puesto_id`.
   * Acumular por `linea.producto` la cantidad total (`int`) y el subtotal (`round(cantidad * precio, 2)`).
   * Ordenar productos de mayor a menor monto vendido (`-total_producto`, desempate alfabético por `producto`).
4. **Reutilización contable (invariante del Lab 07):**
   * Invocar directamente `liquidar_puesto(montos_productos, retencion_pct=retencion_pct)` de `src/pedidos/liquidacion.py` para obtener `total_bruto`, `retencion` y `total_neto`, garantizando la invariante `total_neto + retencion == total_bruto`.
5. **Saneamiento CSV (OWASP CSV Injection):**
   * Función auxiliar `_sanear_celda(texto: str) -> str`: si `texto` empieza con cualquiera de `("=", "+", "-", "@")`, anteponer `"'"`.
   * Serializar con `csv.writer(..., delimiter=";", lineterminator="\n")` incluyendo cabecera `["producto", "cantidad_vendida", "total_soles"]`, filas por producto con 2 decimales y 3 filas de cierre (`TOTAL_BRUTO`, `RETENCION`, `TOTAL_NETO`).

## 3. Restricciones de calidad
* Complejidad ciclomática máxima **B** (`CC <= 10`) medida con `radon cc`.
* Cobertura de pruebas $\ge 85\%$ en `src/pedidos/reportes.py`.
* Cero hallazgos en `ruff` (reglas `E, F, B, S, C90`) y `bandit`.