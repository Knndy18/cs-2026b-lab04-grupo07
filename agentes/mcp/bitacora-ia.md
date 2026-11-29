# Bitácora de Interacciones con Asistente de IA – Laboratorio 11

**Proyecto:** San Camilo en Línea (Mercado San Camilo)  
**Periodo:** 23/11/2026 – 28/11/2026  
**Asistente utilizado:** Gemini / GitHub Copilot (modo agente)

---

## Registro de interacciones técnicas (E1 – E7)

### Interacción 1 — Diseño del catálogo MCP y separación de primitivas (E1)
* **Objetivo:** Definir qué capacidades de *San Camilo en Línea* exponer como herramientas, recursos o prompts cumpliendo la restricción de una sola herramienta de escritura no destructiva.
* **Prompt / Consulta:** *"A partir de los módulos `catalogo.py`, `comisiones.py`, `liquidacion.py` y `estados.py` de San Camilo en Línea, propón un catálogo MCP con 3 herramientas de lectura, 1 de escritura que solo cree borradores, recursos URI y prompts del Lab 09."*
* **Respuesta / Resultado:** Se estructuró `catalogo-mcp.md` con `buscar_producto`, `pedidos_por_puesto`, `liquidar_ventas_puesto` (solo lectura), `registrar_pedido_borrador` (única escritura), los recursos `sancamilo://catalogo/puestos`, `sancamilo://pedidos/estados`, `sancamilo://adr/{numero}` y los prompts `criterios_aceptacion` y `oferta_del_dia`.
* **Decisión del equipo:** Aprobado sin cambios; se verificó que la escritura usara `open("x")` para garantizar que nunca sobrescriba pedidos existentes.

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
* **Respuesta / Resultado:** Se implementó `traza_mcp.py` y al ejecutarlo sobre la traza real de E4 se contabilizaron 16 mensajes (10,607 bytes), 1,183.71 ms en `server/discover` y 6.14 ms de latencia media en consultas de lectura.
* **Decisión del equipo:** Aprobado; los números calculados por el script se integraron directamente en `protocolo.md`.

---

### Interacción 4 — Optimización del catálogo para reducir costo de contexto (E6)
* **Objetivo:** Reducir el consumo de tokens por turno del catálogo de herramientas sin perder precisión en la selección de argumentos del agente.
* **Prompt / Consulta:** *"Analiza el tamaño en caracteres y tokens del catálogo serializado por `HerramientasMCP.catalogo()` en `mcp_trafico.jsonl` y optimiza las descripciones de `sancamilo_mcp.py` sin fusionar herramientas."*
* **Respuesta / Resultado:** Se compactaron las descripciones eliminando prosa redundante con el `inputSchema` y usando notación concisa (`P12|P34|P101|P102`, `BORRADOR|CONFIRMADO|PAGADO|CANCELADO`), bajando el catálogo de **3,619 caracteres (~905 tokens)** a **2,223 caracteres (~556 tokens)** (-38.6 %).
* **Decisión del equipo:** Aprobado y validado repitiendo la consulta de negocio de E4, comprobando que el agente siguió eligiendo correctamente todas las herramientas.

---

### Interacción 5 — Ampliación del auditor de seguridad con dos reglas nuevas (E7)
* **Objetivo:** Incorporar dos reglas adicionales en `agentes/mcp/cliente/auditar.py` y verificar su comportamiento frente a `sancamilo_mcp.py` y `terceros/clima_mcp.py`.
* **Prompt / Consulta:** *"Extiende `cliente/auditar.py` con dos reglas nuevas: detectar herramientas de escritura sin `destructiveHint` explícito y parámetros `string` sin límite de longitud ni valores acotados."*
* **Respuesta / Resultado:** Se añadieron ambas verificaciones en `auditar.py`. Al ejecutarlo sobre `clima_mcp.py` reportó 6 hallazgos (`2 ALTA`, `3 MEDIA`, `1 BAJA`, código de salida `1`), mientras que sobre `sancamilo_mcp.py` reportó `[OK] sin hallazgos` (código de salida `0`).
* **Decisión del equipo:** Aprobado; los resultados y controles quedaron documentados en `agentes/mcp/seguridad.md`.
