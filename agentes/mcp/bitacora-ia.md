# Bitácora de Interacciones con Asistente de IA – Laboratorio 11

**Proyecto:** San Camilo en Línea (Mercado San Camilo)  
**Periodo:** 23/11/2026 – 28/11/2026  
**Asistente utilizado:** Gemini / GitHub Copilot (modo agente)

---

## Registro de interacciones técnicas (E1 – E8 y Reto MRTR)

### Interacción 1 — Diseño del catálogo MCP y separación de primitivas (E1)
* **Objetivo:** Definir qué capacidades de *San Camilo en Línea* exponer como herramientas, recursos o prompts cumpliendo la restricción de una sola herramienta de escritura no destructiva.
* **Prompt / Consulta:** *"A partir de los módulos `catalogo.py`, `comisiones.py`, `liquidacion.py` y `estados.py` de San Camilo en Línea, propón un catálogo MCP con 3 herramientas de lectura, 1 de escritura que solo cree borradores, recursos URI y prompts del Lab 09."*
* **Respuesta / Resultado:** Se estructuró `agentes/mcp/diseno/catalogo-mcp.md` con `buscar_producto`, `pedidos_por_puesto`, `liquidar_ventas_puesto` (solo lectura), `registrar_pedido_borrador` (única escritura), los recursos `sancamilo://catalogo/puestos`, `sancamilo://pedidos/estados`, `sancamilo://adr/{numero}` y los prompts `criterios_aceptacion` y `oferta_del_dia`.
* **Decisión del equipo:** Aprobado; se verificó que la escritura usara `open("x")` para garantizar que nunca sobrescriba pedidos existentes.

---

### Interacción 2 — Implementación del servidor MCP y salida estructurada `TypedDict` (E2)
* **Objetivo:** Implementar `sancamilo_mcp.py` con el SDK `mcp>=2` (protocolo `2026-07-28`), reutilizando la lógica de `src/pedidos/` sin duplicarla y publicando `outputSchema`.
* **Prompt / Consulta:** *"Implementa `sancamilo_mcp.py` llamando a `obtener_catalogo_visible`, `calcular_comision_pedido` y `liquidar_puesto`, con `TypedDict` para salida estructurada y validación anti path-traversal en `sancamilo://adr/{numero}`."*
* **Respuesta / Resultado:** Se generó el servidor funcional en `agentes/mcp/servidor_mcp/sancamilo_mcp.py` con validaciones de rango, manejo de `ToolError` / `ResourceError` y anotaciones `ToolAnnotations`.
* **Sugerencia corregida por el equipo:** En la primera versión generada, el asistente invocó `Pedido(id_pedido=siguiente, ...)` y luego accedió a `pedido.id_pedido` dentro de `pedidos_por_puesto`, pero en nuestra entidad `src/pedidos/despues/servicio.py` el atributo se llama `pedido.id`. Corregimos la lectura a `"id_pedido": pedido.id` antes de ejecutar `explorar.py` y `pytest`.

---

### Interacción 3 — Construcción del analizador de trazas JSON-RPC `traza_mcp.py` (E6)
* **Objetivo:** Generar automáticamente el diagrama de secuencia Mermaid y las métricas de latencia y bytes a partir de `agentes/mcp/trazas/mcp_trafico.jsonl`.
* **Prompt / Consulta:** *"Crea `agentes/mcp/cliente/traza_mcp.py` para leer `mcp_trafico.jsonl`, calcular latencias medias y bytes por método JSON-RPC 2026-07-28, y exportar `secuencia_mcp.mmd` marcando con `--x` los resultados con `isError: true`."*
* **Respuesta / Resultado:** Se implementó `traza_mcp.py` y al re-ejecutarlo sobre la traza real regenerada post-optimización (`ejecutar_mcp.py`) se contabilizaron **16 mensajes (12,529 bytes: 2,426 B enviados y 10,103 B recibidos)**, `2,184.79 ms` en `server/discover` y `3.91 ms` de latencia media en consultas de lectura.
* **Sugerencia corregida por el equipo:** Una redacción previa de `protocolo.md` reportaba cifras calculadas manualmente (`10,607 bytes` y sumas desfasadas); se reemplazaron íntegramente por la salida exacta de `traza_mcp.py` y el análisis directo de `mcp_trafico.jsonl`.

---

### Interacción 4 — Optimización real del catálogo para reducir costo de contexto (E6)
* **Objetivo:** Aplicar realmente sobre `sancamilo_mcp.py` la reducción de consumo de tokens por turno del catálogo sin perder precisión ni romper mensajes de error.
* **Prompt / Consulta:** *"Compacta los docstrings de `sancamilo_mcp.py` bajo 350 caracteres manteniendo los valores válidos, añade `maxLength` en `inputSchema` con `Field(json_schema_extra=...)` sin romper los `ToolError` en español, y mide `HerramientasMCP.catalogo()` antes y después."*
* **Respuesta / Resultado:** Se redujeron las descripciones (`buscar_producto`: `440 -> 119` chars; `pedidos_por_puesto`: `332 -> 139` chars; `liquidar_ventas_puesto`: `389 -> 124` chars; `registrar_pedido_borrador`: `502 -> 212` chars), bajando `json.dumps(HerramientasMCP.catalogo())` de **2,784 chars (~696 tokens)** a **1,846 chars (~462 tokens)** (**-33.7 %**, `-234 tokens` por turno) y `tools/list` de **6,358 B** a **5,383 B**.
* **Decisión del equipo:** Aprobado y validado re-ejecutando `ejecutar_mcp.py` y las pruebas de contrato, comprobando que el agente siguió eligiendo correctamente todas las herramientas y autocorrigiendo `"ENVIADO"` a `"PAGADO"`.

---

### Interacción 5 — Endurecimiento del auditor de seguridad y pruebas automatizadas (E7)
* **Objetivo:** Garantizar que `auditar.py` valide las dos reglas nuevas sin atajos y comprobarlo con pruebas unitarias en `test_auditar.py`.
* **Prompt / Consulta:** *"Elimina la excepción por texto en la regla de parámetros `string` sin cota de `auditar.py`, verifica que `sancamilo_mcp.py` pase con `[OK] sin hallazgos` y crea `test_auditar.py`."*
* **Sugerencia corregida por el equipo:** La versión inicial de la segunda regla en `auditar.py` omitía revisar parámetros `string` cuando la descripción contenía tokens como `P12` o `BORRADOR`, lo cual permitía evadir la auditoría en servidores maliciosos. Se eliminó ese *bypass* en `evaluar_herramienta()`, se publicaron `maxLength` reales en `sancamilo_mcp.py`, y se añadieron 4 pruebas en `agentes/mcp/pruebas/test_auditar.py` comprobando que `sancamilo_mcp.py` da `[OK] sin hallazgos` (`exit 0`) mientras un servidor envenenado se bloquea (`exit 1`).

---

### Interacción 6 — Confirmación de varias vueltas MRTR `input_required` (Reto Opción B, `2026-07-28`)
* **Objetivo:** Hacer que `registrar_pedido_borrador` soporte respuestas intermedias `input_required` para pedir confirmación antes de crear el borrador sin romper clientes sin elicitación.
* **Prompt / Consulta:** *"Integra un resolver `Resolve(_confirmar_borrador_mrtr)` en `sancamilo_mcp.py` usando `ConfirmacionBorrador` y `Elicit` solo cuando el cliente `2026-07-28` declare capacidad de elicitación, y pruébalo con `allow_input_required=True` y `elicitation_callback`."*
* **Respuesta / Resultado:** Se extrajo el helper compartido `_preparar_borrador()` para evitar duplicar validaciones y se cubrió el flujo de dos vueltas (aceptación y cancelación sin escritura en disco) en `agentes/mcp/pruebas/test_servidor_mcp.py`.
* **Decisión del equipo:** Aprobado tras verificar en `pytest` que los 26 casos de `agentes/mcp/pruebas/` pasan sin red ni LLM.
