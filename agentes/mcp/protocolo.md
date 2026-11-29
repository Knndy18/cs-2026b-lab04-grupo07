# Análisis del Protocolo MCP y Costo de Contexto (E6)

**Proyecto:** San Camilo en Línea (Mercado San Camilo)  
**Servidor:** `sancamilo` (`agentes/mcp/servidor_mcp/sancamilo_mcp.py`)  
**Protocolo y transporte:** MCP `2026-07-28` (sin sesión) sobre `stdio`  
**Fuente de traza:** `agentes/mcp/trazas/mcp_trafico.jsonl`

---

## 1. Diagrama de secuencia del tráfico JSON-RPC real

El siguiente diagrama fue generado automáticamente con `python agentes/mcp/cliente/traza_mcp.py` (`agentes/mcp/trazas/secuencia_mcp.mmd`) a partir de la traza capturada por `espia.py` durante la ejecución del agente sobre el puesto `P12` (lectura de recurso, consulta de producto, recuperación ante error de estado, liquidación financiera y registro de pedido borrador con aprobación humana):

```mermaid
sequenceDiagram
    autonumber
    actor H as Humano
    participant A as Agente (host MCP)
    participant S as Servidor MCP sancamilo

    A->>S: server/discover
    S-->>A: versiones 2026-07-28 + capacidades [2184.79 ms]
    A->>S: tools/list
    S-->>A: 4 herramientas con esquema [15.05 ms]
    A->>S: resources/read sancamilo://pedidos/estados
    S-->>A: recurso (resultType=complete) [3.35 ms]
    A->>S: tools/call buscar_producto(consulta='Manzana', puesto_id='P12')
    S-->>A: resultado (resultType=complete) [2.16 ms]
    A->>S: tools/call pedidos_por_puesto(puesto_id='P12', estado='ENVIADO')
    S--xA: error (isError=true): Error executing tool pedidos_por_puesto: Estado desconocido 'ENVIADO'. Valo... [5.63 ms]
    A->>S: tools/call pedidos_por_puesto(puesto_id='P12', estado='PAGADO')
    S-->>A: resultado (resultType=complete) [3.70 ms]
    A->>S: tools/call liquidar_ventas_puesto(puesto_id='P12')
    S-->>A: resultado (resultType=complete) [4.16 ms]
    A->>H: ¿Apruebas registrar_pedido_borrador?
    H-->>A: Sí (aprobado)
    A->>S: tools/call registrar_pedido_borrador(puesto_id='P12', producto_id='PRD-01', cantidad=2, distrito='Cercado', alias_cliente='CLI-ANON-10')
    S-->>A: resultado (resultType=complete) [3.60 ms]
```

---

## 2. Métricas del tráfico JSON-RPC (`mcp_trafico.jsonl`)

### 2.1 Resumen global de la sesión
* **Total de mensajes JSON-RPC 2.0:** **16 mensajes** (8 peticiones `cliente -> servidor` y 8 respuestas `servidor -> cliente`).
* **Volumen total transferido:** **12,529 bytes** (`2,426 bytes` enviados por el host; `10,103 bytes` devueltos por el servidor).
* **Mayor carga útil:** la respuesta a `tools/list` (`id: 2`), que concentra **5,044 bytes** (40.3 % del tráfico total) porque incluye descripciones, `annotations`, `inputSchema` con `maxLength` y el `outputSchema` completo (`$defs`) de las 4 herramientas en `mcp 2.3.0`.
* **Errores de protocolo (JSON-RPC `error`):** 0.
* **Errores de negocio (`isError: true`):** 1 (`id: 5` en `pedidos_por_puesto` por estado `"ENVIADO"`), autocorregido por el agente en el siguiente turno (`id: 6`).

### 2.2 Latencia y tamaño por método JSON-RPC

| Método JSON-RPC | Llamadas | Latencia media (ms) | Bytes envío | Bytes respuesta | Observación técnica |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `server/discover` | 1 | **2,184.79 ms** | 246 B | 596 B | Incluye el arranque en frío del subproceso Python e importación de `src/pedidos/` y `mcp`. |
| `tools/list` | 1 | **15.05 ms** | 241 B | 5,044 B | Descubrimiento del catálogo completo (4 herramientas) con `inputSchema` y `outputSchema`. |
| `resources/read` | 1 | **3.35 ms** | 281 B | 1,494 B | Lectura bajo demanda de `sancamilo://pedidos/estados` con reglas y diagrama Mermaid. |
| `tools/call` (solo lectura) | 4 | **3.91 ms** | 1,263 B | 2,591 B | Consultas en memoria (`2.16 ms` a `5.63 ms`), con sobrecarga IPC mínima sobre `stdio`. |
| `tools/call` (escritura) | 1 | **3.60 ms** | 395 B | 378 B | `registrar_pedido_borrador`: valida dominio y crea exclusivamente `PEDIDO-03.json` con `open("x")`. |
| **Total / Global** | **8 pares** | **277.81 ms** | **2,426 B** | **10,103 B** | El **98.3 %** del tiempo total de IPC en la sesión se concentra en el arranque inicial (`server/discover`). |

### 2.3 Características del protocolo 2026-07-28 observadas
1. **Arquitectura sin sesión (*stateless*):** No existe saludo `initialize` ni `notifications/initialized`. Cada petición de `cliente -> servidor` transporta explícitamente su versión y capacidades dentro de `params._meta` (`"io.modelcontextprotocol/protocolVersion": "2026-07-28"`).
2. **Metadatos de caché:** El servidor responde con `"cacheScope": "private"` y `"ttlMs": 0`, indicando al host que los datos de pedidos y stock son dinámicos y no deben cachearse entre turnos.
3. **Salida estructurada tipada:** Las 4 herramientas exponen `outputSchema` y devuelven `structuredContent` validado (`TypedDict` / cadena tipada), permitiendo que `HerramientasMCP` serialice directamente datos limpios sin parsear texto libre.

---

## 3. Costo de contexto del catálogo y optimización

### 3.1 Medición real del catálogo (`HerramientasMCP.catalogo()`, antes vs. después)
En cada iteración del bucle ReAct, el adaptador `HerramientasMCP.catalogo()` serializa la descripción de cada herramienta junto con `inputSchema.properties` y la herramienta virtual `leer_recurso`. Usando la aproximación estándar ($\text{tokens} \approx \text{caracteres} / 4$):

| Elemento en `json.dumps(catalogo())` | Caracteres (Antes) | Tokens aprox. (Antes) | Caracteres (Después) | Tokens aprox. (Después) | Ahorro |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `buscar_producto` | 591 | ~148 | 304 | ~76 | -48.6 % |
| `pedidos_por_puesto` | 480 | ~120 | 305 | ~76 | -36.5 % |
| `liquidar_ventas_puesto` | 549 | ~137 | 290 | ~73 | -47.2 % |
| `registrar_pedido_borrador` | 799 | ~200 | 577 | ~144 | -27.8 % |
| `leer_recurso` (adaptador host) | 94 | ~24 | 94 | ~24 | 0.0 % |
| *Envoltorio JSON del diccionario* | 271 | ~68 | 276 | ~69 | +1.8 % |
| **Total `HerramientasMCP.catalogo()`** | **2,784 chars** | **~696 tokens** | **1,846 chars** | **~462 tokens** | **-33.7 % (-234 tokens)** |

Asimismo, la carga serializada de `tools/list` (`model_dump` con `mcp 2.3.0`) bajó de **6,358 bytes** a **5,383 bytes** (-975 bytes / -15.3 %) aun incorporando las restricciones explícitas `maxLength` en todos los parámetros de texto.

### 3.2 Optimización aplicada en `sancamilo_mcp.py`
Se aplicaron dos ajustes de ingeniería de contexto sobre `agentes/mcp/servidor_mcp/sancamilo_mcp.py` sin fusionar herramientas (preservando el mínimo privilegio entre lectura y escritura):
1. **Eliminación de prosa redundante con `inputSchema`:** Se redujeron las descripciones largas (`buscar_producto`: `440 -> 119` chars; `pedidos_por_puesto`: `332 -> 139` chars; `liquidar_ventas_puesto`: `389 -> 124` chars; `registrar_pedido_borrador`: `502 -> 212` chars), manteniendo cada docstring bajo 220 caracteres (sin alertas de longitud en `auditar.py`).
2. **Notación compacta de dominios válidos y `maxLength` en esquema:** Se reemplazaron enumeraciones narrativas por listas delimitadas (`P12|P34|P101|P102`, `BORRADOR|CONFIRMADO|PAGADO|CANCELADO`, `Cercado|Yanahuara|Cayma|Otro`) y se anotaron los límites de longitud (`Annotated[str, Field(json_schema_extra={"maxLength": ...})]`).

### 3.3 Verificación de comportamiento tras la optimización
Al volver a ejecutar la consulta de negocio completa (`python agentes/mcp/agente/ejecutar_mcp.py`, ahorrando **234 tokens por paso**, equivalente a **~1,638 tokens ahorrados** en la traza de 7 pasos):
* El agente **mantuvo el 100 % de precisión** en toda la secuencia (`leer_recurso` $\rightarrow$ `buscar_producto` $\rightarrow$ `pedidos_por_puesto` con autocorrección $\rightarrow$ `liquidar_ventas_puesto` $\rightarrow$ `registrar_pedido_borrador` con aprobación humana).
* Las 26 pruebas automatizadas de `agentes/mcp/pruebas/` y el cliente `explorar.py` continuaron pasando en verde sin pérdida de claridad ni de capacidad de recuperación ante errores.
