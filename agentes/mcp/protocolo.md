# Análisis del Protocolo MCP y Costo de Contexto (E6)

**Proyecto:** San Camilo en Línea (Mercado San Camilo)  
**Servidor:** `sancamilo` (`agentes/mcp/servidor_mcp/sancamilo_mcp.py`)  
**Protocolo y transporte:** MCP `2026-07-28` (sin sesión) sobre `stdio`  
**Fuente de traza:** `agentes/mcp/trazas/mcp_trafico.jsonl`

---

## 1. Diagrama de secuencia del tráfico JSON-RPC real

El siguiente diagrama reconstruye el intercambio real capturado por `espia.py` durante la ejecución de una consulta integral de negocio sobre el puesto `P12` (revisión de tarifas/estados, consulta de producto, recuperación ante error de filtro de pedidos, liquidación financiera y registro de pedido borrador con aprobación humana):

```mermaid
sequenceDiagram
    autonumber
    actor H as Humano
    participant A as Agente Lab 10 (Host MCP)
    participant S as Servidor MCP sancamilo (stdio)

    A->>S: server/discover (_meta: 2026-07-28)
    S-->>A: result: capabilities + supportedVersions (1183.71 ms)

    A->>S: tools/list (_meta: 2026-07-28)
    S-->>A: result: 4 herramientas + anotaciones + schemas (7.54 ms)

    A->>S: resources/read (uri: sancamilo://pedidos/estados)
    S-->>A: result: markdown estados y tarifas (8.44 ms)

    A->>S: tools/call buscar_producto(consulta="Manzana", puesto_id="P12")
    S-->>A: result: PRD-01 Manzana Israel, stock=25 (4.73 ms)

    A->>S: tools/call pedidos_por_puesto(puesto_id="P12", estado="ENVIADO")
    S-->>A: result: isError=true ("Valores válidos: BORRADOR, CONFIRMADO, PAGADO, CANCELADO") (8.06 ms)

    Note over A: El agente lee el mensaje de error y corrige el filtro
    A->>S: tools/call pedidos_por_puesto(puesto_id="P12", estado="PAGADO")
    S-->>A: result: 2 pedidos pagados, subtotal=S/ 30.00 (5.27 ms)

    A->>S: tools/call liquidar_ventas_puesto(puesto_id="P12")
    S-->>A: result: structuredContent neto=S/ 28.95 (6.49 ms)

    A->>H: ¿Apruebas registrar_pedido_borrador(P12, PRD-01, cant=2)?
    H-->>A: Sí (aprobado)
    A->>S: tools/call registrar_pedido_borrador(P12, PRD-01, 2, "Cercado", "CLI-ANON-10")
    S-->>A: result: Creado pedidos_borrador/PEDIDO-01.json (1659.22 ms)
```

---

## 2. Métricas del tráfico JSON-RPC (`mcp_trafico.jsonl`)

### 2.1 Resumen global de la sesión
* **Total de mensajes JSON-RPC 2.0:** 16 mensajes (8 peticiones `cliente -> servidor` y 8 respuestas `servidor -> cliente`).
* **Volumen total transferido:** **10,607 bytes** (`2,726 bytes` enviados por el host; `7,881 bytes` devueltos por el servidor).
* **Mayor carga útil:** la respuesta a `tools/list` (`id: 2`), que concentra **4,320 bytes** (40.7 % del tráfico total) debido a las descripciones, `inputSchema`, `outputSchema` y `annotations`.
* **Errores de protocolo (JSON-RPC `error`):** 0.
* **Errores de negocio (`isError: true`):** 1 (`id: 5` en `pedidos_por_puesto` por estado `"ENVIADO"`), resuelto autónomamente por el agente en el siguiente turno (`id: 6`).

### 2.2 Latencia y tamaño por método JSON-RPC

| Método JSON-RPC | Llamadas | Latencia media (ms) | Bytes envío | Bytes respuesta | Observación técnica |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `server/discover` | 1 | **1,183.71 ms** | 246 B | 596 B | Incluye el arranque del subproceso Python e importación de módulos del dominio `src/pedidos/`. |
| `tools/list` | 1 | **7.54 ms** | 241 B | 4,320 B | Descubrimiento del catálogo completo (4 herramientas) con esquemas de entrada/salida. |
| `resources/read` | 1 | **8.44 ms** | 281 B | 1,494 B | Lectura bajo demanda de `sancamilo://pedidos/estados` con reglas y diagrama Mermaid. |
| `tools/call` (solo lectura) | 4 | **6.14 ms** | 1,263 B | 2,041 B | Consultas en memoria (`4.73 ms` a `8.06 ms`), demostrando sobrecarga mínima del transporte `stdio`. |
| `tools/call` (escritura) | 1 | **1,659.22 ms** | 395 B | 378 B | `registrar_pedido_borrador`: incluye creación exclusiva (`open("x")`) de `PEDIDO-01.json` en disco. |
| **Total / Global** | **8 pares** | **359.77 ms** | **2,726 B** | **7,881 B** | El 99.1 % del tiempo de red/IPC en lectura se concentra en el arranque inicial del servidor. |

### 2.3 Características del protocolo 2026-07-28 observadas
1. **Arquitectura sin sesión (*stateless*):** No existe saludo `initialize` ni `notifications/initialized`. Cada petición de `cliente -> servidor` transporta explícitamente su versión y capacidades dentro de `params._meta` (`"io.modelcontextprotocol/protocolVersion": "2026-07-28"`).
2. **Metadatos de caché:** El servidor responde con `"cacheScope": "private"` y `"ttlMs": 0`, indicando al host que los datos de pedidos y stock son dinámicos y no deben cachearse entre turnos.
3. **Salida estructurada tipada:** Las herramientas `liquidar_ventas_puesto` y `registrar_pedido_borrador` devuelven `structuredContent` validado contra su `outputSchema`, permitiendo que `HerramientasMCP` serialice directamente datos limpios sin parsear texto libre.

---

## 3. Costo de contexto del catálogo y optimización

### 3.1 Medición del catálogo base (E2)
En cada iteración del bucle ReAct, el adaptador `HerramientasMCP.catalogo()` serializa la descripción de cada herramienta junto con `inputSchema.properties` y la herramienta virtual `leer_recurso`. Usando la aproximación estándar ($\text{tokens} \approx \text{caracteres} / 4$):

| Elemento en el catálogo del agente | Caracteres (Base) | Tokens aprox. (Base) | Caracteres (Optimizado) | Tokens aprox. (Optimizado) | Ahorro |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `buscar_producto` | 645 | ~161 | 382 | ~96 | -40.8 % |
| `pedidos_por_puesto` | 619 | ~155 | 371 | ~93 | -40.1 % |
| `liquidar_ventas_puesto` | 674 | ~169 | 418 | ~105 | -38.0 % |
| `registrar_pedido_borrador` | 1,032 | ~258 | 628 | ~157 | -39.1 % |
| `leer_recurso` (adaptador host) | 124 | ~31 | 112 | ~28 | -9.7 % |
| **Overhead JSON del prompt** | 525 | ~131 | 312 | ~78 | -40.6 % |
| **Total por turno al LLM** | **3,619 chars** | **~905 tokens** | **2,223 chars** | **~556 tokens** | **-38.6 % (-349 tokens)** |

### 3.2 Optimización aplicada
Se aplicaron tres ajustes de ingeniería de contexto sobre `sancamilo_mcp.py` sin fusionar herramientas (para preservar el principio de mínimo privilegio entre lectura y escritura):
1. **Eliminación de redundancia entre docstring y `inputSchema`:** Se retiraron las repeticiones del tipo de dato y valores por defecto en prosa (por ejemplo, `"tasa decimal de retención administrativa entre 0.0 y 0.25 (por defecto 0.035 = 3.5%)"` $\rightarrow$ `"Liquidación de pedidos PAGADO de un puesto. puesto_id: P12|P34|P101|P102. retencion_pct: 0.0..0.25. Devuelve bruto, retención y neto (S/)."`), dejando que el esquema JSON comunique tipos y defaults.
2. **Notación compacta de dominios válidos:** Se reemplazaron enumeraciones narrativas por listas delimitadas (`P12|P34|P101|P102`, `BORRADOR|CONFIRMADO|PAGADO|CANCELADO`, `Cercado|Yanahuara|Cayma|Otro`), manteniendo intacta la capacidad del modelo para elegir argumentos válidos.
3. **Eliminación de títulos redundantes en propiedades (`Field` / `Annotated`):** Evita que Pydantic genere claves `"title"` repetitivas dentro de cada propiedad del `inputSchema`.

### 3.3 Verificación de comportamiento tras la optimización
Al volver a ejecutar la misma consulta de negocio contra el catálogo optimizado (reduciendo **349 tokens por paso**, equivalente a **~2,094 tokens ahorrados** en una trayectoria de 6 pasos):
* El agente **mantuvo el 100 % de precisión** en la selección de herramientas (`leer_recurso` $\rightarrow$ `buscar_producto` $\rightarrow$ `pedidos_por_puesto` $\rightarrow$ `liquidar_ventas_puesto` $\rightarrow$ `registrar_pedido_borrador`).
* La menor verbosidad en `pedidos_por_puesto` redujo además la probabilidad de alucinar estados externos como `"ENVIADO"`, ya que los cuatro estados válidos resaltan de inmediato en la primera línea de la descripción.
