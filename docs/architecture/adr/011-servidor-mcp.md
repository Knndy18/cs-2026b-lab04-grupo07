# ADR-011: Exposición del dominio mediante servidor MCP (Model Context Protocol)

* **Estado:** Aceptado
* **Fecha:** 2026-11-28
* **Contexto:** Laboratorio 11 — Protocolos y conectividad de contexto (Proyecto *San Camilo en Línea*)
* **Decisores:** Equipo de Desarrollo (Grupo 07)

---

## 1. Contexto y problema

En el Laboratorio 10 implementamos un agente autónomo cuyas herramientas estaban acopladas directamente en el código Python del propio agente (`function calling` local). Si el equipo desea consumir las mismas capacidades de consulta y registro de *San Camilo en Línea* desde otros entornos —como GitHub Copilot en VS Code, Claude Code, Gemini CLI o un agente externo—, sería necesario reescribir adaptadores específicos para cada host ($N \times M$ integraciones), duplicando validaciones de dominio y políticas de seguridad.

Requerimos un mecanismo estándar para publicar una sola vez las herramientas, recursos y plantillas del dominio, manteniendo el principio de mínimo privilegio y reutilizando el núcleo ReAct del Laboratorio 10 sin modificarlo.

---

## 2. Decisión arquitectónica

Se decide exponer el dominio de *San Camilo en Línea* mediante un **servidor MCP local** implementado con el SDK oficial de Python (`mcp >= 2`) siguiendo la especificación vigente **`2026-07-28`** (*stateless* / sin sesión) sobre transporte **`stdio`**, ubicado en `agentes/mcp/servidor_mcp/sancamilo_mcp.py`.

### 2.1 Superficie expuesta vs. excluida
* **Herramientas expuestas (4):**
  1. `buscar_producto` (solo lectura): consulta productos visibles delegando en `obtener_catalogo_visible()`.
  2. `pedidos_por_puesto` (solo lectura): lista pedidos anonimizados por puesto y estado, calculando comisiones con `calcular_comision_pedido()`.
  3. `liquidar_ventas_puesto` (solo lectura): calcula la liquidación financiera neta (`TypedDict` con `outputSchema`) delegando en `liquidar_puesto()`.
  4. `registrar_pedido_borrador` (**única herramienta de escritura**): crea exclusivamente archivos nuevos `pedidos_borrador/PEDIDO-NN.json` mediante apertura exclusiva (`open("x")`), sin modificar ni eliminar registros existentes.
* **Recursos expuestos (3):** `sancamilo://catalogo/puestos`, `sancamilo://pedidos/estados` y la plantilla parametrizada `sancamilo://adr/{numero}`.
* **Prompts expuestos (2):** `criterios_aceptacion` y `oferta_del_dia`, reutilizados del Laboratorio 09 con delimitadores XML contra inyección indirecta.
* **Qué NO se expone:** Operaciones de borrado o actualización de pedidos, acceso directo a `src/` o `tests/`, credenciales/variables de entorno ni datos personales reales de clientes (se emplean alias anonimizados `CLI-ANON-NN`).

### 2.2 Transporte y protocolo (`2026-07-28` sobre `stdio`)
* Se selecciona **`stdio`** como transporte principal porque el servidor opera localmente junto al repositorio del proyecto sin requerir exposición de puertos de red ni infraestructura OAuth 2.1.
* Al adoptar la especificación **`2026-07-28`**, se elimina el estado de sesión (`initialize` / `notifications/initialized`); cada mensaje JSON-RPC 2.0 es autocontenido mediante `params._meta` y el servidor anuncia sus capacidades mediante `server/discover`.
* Para integrar el servidor con el agente del Laboratorio 10 sin alterar su bucle ReAct ni su validador de contrato, se aplica el patrón **Adapter** en `agentes/mcp/agente/herramientas_mcp.py`.

### 2.3 Controles de seguridad implementados
1. **Anotaciones explícitas, HITL y MRTR (`input_required`):** Las 3 herramientas de consulta declaran `read_only_hint=True, open_world_hint=False`, mientras que `registrar_pedido_borrador` declara `read_only_hint=False, destructive_hint=False`. El adaptador del agente (`herramientas_de_escritura()`) exige aprobación humana en consola y, cuando el cliente `2026-07-28` soporta elicitación, el servidor emite `InputRequiredResult` (`resultType: "input_required"`) mediante `ConfirmacionBorrador` antes de escribir en disco.
2. **Validación estricta de dominio y errores recuperables:** Toda entrada fuera de dominio o rango (incluyendo validación en prompts y `maxLength` publicado en `inputSchema`) lanza `ToolError` (`isError: true`) o error de parámetros, permitiendo que el modelo se autocorrija sin abortar la ejecución.
3. **Protección contra *path traversal*:** El recurso `sancamilo://adr/{numero}` valida `^\d{3}$` y comprueba `archivo.resolve().is_relative_to(adr_dir)`.
4. **Auditoría preventiva de catálogos:** Se incorpora el auditor estático `cliente/auditar.py` (ampliado con reglas de `destructiveHint` y cotas `maxLength`/`enum` cubiertas por `test_auditar.py`) para inspeccionar servidores propios y de terceros antes de conectarlos.

---

## 3. Alternativas descartadas

| Alternativa | Motivo de descarte |
| :--- | :--- |
| **Mantener `function calling` interno en el agente (Lab 10)** | Acopla las herramientas a un único agente en Python; impide reutilizarlas desde VS Code/Copilot, Claude Code o Gemini CLI sin duplicar código ($N \times M$). |
| **Exponer una API REST directa (FastAPI / OpenAPI)** | Obliga a construir manualmente esquemas de descubrimiento para cada host, carece de soporte nativo para recursos pasivos (`resources/read`), plantillas de prompts del equipo (`prompts/get`) y anotaciones estándar de riesgo (`readOnlyHint`, `destructiveHint`). |
| **Transporte `Streamable HTTP` en producción remota** | Añade complejidad innecesaria de gestión de tokens OAuth 2.1, TLS y despliegue en red para un servidor de herramientas de desarrollo y consulta local del repositorio. |

---

## 4. Consecuencias

### Positivas
* **Reutilización $N + M$:** El mismo servidor `sancamilo_mcp.py` funciona tanto con el agente propio del Lab 10 como con hosts reales (VS Code / Copilot, Claude Code, Gemini CLI, Antigravity) sin modificar la lógica de negocio.
* **Observabilidad y bajo costo de contexto:** El tráfico JSON-RPC puede auditarse línea por línea (`espia.py`) y tras optimizar las descripciones del catálogo se redujo el consumo por turno en **33.7 %** (de `2,784` a `1,846` caracteres, ~696 a ~462 tokens en `HerramientasMCP.catalogo()`, y de `6,358` a `5,383` bytes en `tools/list`).

### Negativas / Compromisos
* **Latencia de arranque en frío (`cold start`):** Cada invocación por `stdio` requiere iniciar el intérprete Python e importar los módulos de dominio (`~2.18 s` en `server/discover`), aunque las llamadas posteriores toman entre `2.16 ms` y `5.63 ms`.
* **Confianza en anotaciones:** Las `ToolAnnotations` son metadatos informativos del servidor; conectar servidores externos sigue requiriendo auditoría previa con `auditar.py` y revisión humana.
