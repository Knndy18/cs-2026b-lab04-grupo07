# Especificación: Exportar el resumen de ventas de un puesto (HU-Exportar-Ventas)

**Proyecto:** San Camilo en Línea (Mercado San Camilo)  
**Caso:** N.º 7 — Exportar el resumen de ventas de un puesto en formato CSV  
**Módulo destino:** `src/pedidos/reportes.py`

---

## 1. Historia de usuario

**Como** comerciante o administrador de puesto del Mercado San Camilo,  
**quiero** exportar en formato CSV el resumen de ventas pagadas de mi puesto (`puesto_id`) ordenado de mayor a menor ingreso por producto, junto con el total bruto, la retención administrativa y el total neto a liquidar,  
**para** abrir el reporte de forma segura en hojas de cálculo (Excel / LibreOffice) y conciliar mis ingresos sin riesgo de alteración contable ni ejecución de fórmulas maliciosas.

---

## 2. Criterios de aceptación (Gherkin)

### Escenario 1: Exportación exitosa de ventas pagadas de un puesto
```gherkin
Dado que existen pedidos en distintos estados para el puesto "P12"
Y los pedidos en estado "PAGADO" tienen líneas de "Manzana Israel" (2 x S/ 4.50 = S/ 9.00) y "Papaya Arequipeña" (3 x S/ 6.00 = S/ 18.00)
Cuando exporto el resumen de ventas del puesto "P12" con retención por defecto (3.5 %)
Entonces el CSV tiene la cabecera "producto;cantidad_vendida;total_soles"
Y la primera fila de datos corresponde a "Papaya Arequipeña;3;18.00" (mayor ingreso primero)
Y la segunda fila de datos corresponde a "Manzana Israel;2;9.00"
Y el pie del reporte incluye las filas "TOTAL_BRUTO;27.00", "RETENCION;0.95" y "TOTAL_NETO;26.05"
```

### Escenario 2: Exclusión de pedidos no pagados y de otros puestos
```gherkin
Dado que el puesto "P12" tiene pedidos en estado "BORRADOR", "CONFIRMADO" y "CANCELADO" además de "PAGADO"
Y existen pedidos pagados pertenecientes a otro puesto "P34"
Cuando exporto el resumen de ventas del puesto "P12"
Entonces únicamente se suman las líneas de pedidos "PAGADO" cuyo puesto_id sea "P12"
Y los montos de pedidos "BORRADOR", "CONFIRMADO", "CANCELADO" o de "P34" no alteran el reporte
```

### Escenario 3: Protección contra inyección de fórmulas en nombres de productos (Seguridad OWASP CSV Injection)
```gherkin
Dado que un pedido pagado del puesto "P12" contiene un producto cuyo nombre inicia con "=", "+", "-" o "@" (por ejemplo "=HYPERLINK(\"[http://malicioso.invalid](http://malicioso.invalid)\")")
Cuando exporto el resumen de ventas del puesto "P12"
Entonces el nombre del producto se escribe precedido por un apóstrofo simple (') en la celda CSV
De modo que Excel o LibreOffice lo traten estrictamente como texto plano y nunca como fórmula
```

### Escenario 4: Puesto sin ventas pagadas y validación de parámetros inválidos
```gherkin
Dado un puesto válido "P101" sin pedidos en estado "PAGADO"
Cuando exporto su resumen de ventas
Entonces se genera un CSV válido con la cabecera y las filas de resumen en "0.00"
Pero cuando el identificador de puesto está vacío o tiene formato inválido (distinto de P + dígitos)
Entonces se lanza ValueError con un mensaje descriptivo
```

### Escenario 5: Validación de porcentaje de retención fuera de rango
```gherkin
Dado un puesto válido "P12" con ventas pagadas
Cuando solicito exportar con retencion_pct negativo (-0.05) o mayor a 0.25 (0.50)
Entonces se lanza ValueError indicando que la retención debe estar entre 0.0 y 0.25
```

---

## 3. Fuera de alcance

* No se escribe directamente en el sistema de archivos desde la función de dominio; la función retorna `str` en formato CSV (`;` como delimitador) para mantener pureza funcional.
* No se generan archivos binarios `.xlsx`, `.pdf` ni archivos comprimidos `.zip` / `.gz`.
* No se modifican las entidades `Pedido` ni `LineaPedido` en `src/pedidos/despues/servicio.py`.
* No se calculan tarifas de delivery ni comisiones de plataforma al cliente (ese cálculo pertenece a `ServicioPedidos` y `comisiones.py`).