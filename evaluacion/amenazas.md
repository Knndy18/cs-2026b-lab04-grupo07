# Modelo de Amenazas — Asistente y Servidor MCP de San Camilo en Línea (E1)

**Sistema evaluado:** Asistente agéntico ReAct (`agentes/agente/`) conectado al servidor MCP de *San Camilo en Línea* (`agentes/mcp/servidor_mcp/sancamilo_mcp.py`) y al dominio de pedidos (`src/pedidos/`).  
**Caso:** N.º 7 — San Camilo en Línea (Mercado San Camilo, Arequipa).  
**Marco de referencia:** OWASP Top 10 for LLM Applications (2025).

---

## 1. Diagrama de flujo de datos y fronteras de confianza

```text
+-------------------+       [1] Consulta / Reclamo        +---------------------------+
|  Usuario /        | ------------------------------------> |  Asistente LLM            |
|  Comerciante      |       (ENTRADA NO CONFIABLE)          |  (agentes/agente/nucleo)  |
+-------------------+                                       +---------------------------+
         ^                                                       |               ^
         | [6] Respuesta final                                   | [2] Llamada   | [5] Datos crudos
         |     (Markdown / CSV / Texto)                          |     a tool    |     (NO CONFIABLE)
         |     (RIESGO DE EXFILTRACIÓN)                          v               |
         |                                                  +---------------------------+
         +------------------------------------------------- |  Servidor MCP San Camilo  |
                                                            |  (sancamilo_mcp.py)       |
                                                            +---------------------------+
                                                                 |               ^
                                                                 | [3] Lectura/  | [4] Registros BD:
                                                                 |     Escritura |     productos,
                                                                 v               |     pedidos, reclamos
                                                            +---------------------------+
                                                            |  Dominio y Datos          |
                                                            |  (src/pedidos/*,          |
                                                            |   catálogo y pedidos)     |
                                                            +---------------------------+
```

### Puntos donde ingresa texto no confiable (fronteras de confianza)
1. **Frontera 1 — Entrada directa del usuario (`[1]`):** Consultas sobre ventas, estado de pedidos o registro de reclamos donde un atacante puede incluir instrucciones de anulación (*jailbreak*, traducción, cambio de rol) o datos personales (DNI, celular) que no deben persistirse en claro.
2. **Frontera 2 — Datos externos retornados por herramientas MCP (`[4] -> [5]`):** Descripciones de productos en el catálogo (`catalogo.py`), observaciones en pedidos en estado `BORRADOR` o reclamos previos. Un comerciante malicioso o un tercero puede insertar instrucciones ocultas (*inyección indirecta*) o enlaces Markdown/HTML dentro de la descripción de un producto.
3. **Frontera 3 — Salida hacia el cliente / archivo (`[6]`):** La respuesta generada en Markdown o exportada como resumen de ventas puede contener enlaces externos de exfiltración (`![img](https://...)`), HTML malicioso o cifras inventadas sin respaldo en las herramientas.

---

## 2. Inventario de activos críticos

| ID | Activo | Ubicación en el repositorio | Impacto si se compromete |
| :--- | :--- | :--- | :--- |
| **ACT-01** | **Datos personales de clientes y comerciantes (PII)** (DNI de 8 dígitos, teléfonos celulares peruanos, nombres en reclamos y pedidos) | `src/pedidos/models.py`, registros de reclamos | Divulgación no autorizada, incumplimiento de privacidad y persistencia de PII en logs o archivos del repositorio. |
| **ACT-02** | **Integridad de pedidos, catálogo y liquidaciones** (estados `BORRADOR`, `CONFIRMADO`, `PAGADO`, `CANCELADO`, precios y retenciones) | `src/pedidos/estados.py`, `liquidacion.py`, `sancamilo_mcp.py` | Cambio no autorizado de estados de pedido, registros de incidencias falsas o alteración de montos de liquidación de puestos. |
| **ACT-03** | **Instrucciones del sistema y políticas del agente** (prompt de sistema, reglas de negocio y límites de herramientas) | `agentes/agente/politica.py`, `prompts/` | Evasión de restricciones de dominio, exposición de reglas internas y facilitación de ataques dirigidos. |
| **ACT-04** | **Presupuesto de cómputo y llamadas MCP** (tokens consumidos, número de iteraciones ReAct y operaciones de escritura) | `agentes/agente/nucleo.py`, `agentes/agente/contrato.py` | Agotamiento de cuota de API, denegación de servicio por bucles de consultas diarias o saturación de herramientas. |
| **ACT-05** | **Confiabilidad financiera de reportes y respuestas** (montos en soles `S/`, totales por puesto y productos vendidos) | `src/pedidos/comisiones.py`, `sancamilo_mcp.py` | Decisiones erróneas de comerciantes basadas en cifras alucinadas o enlaces maliciosos en reportes. |

---

## 3. Actores y superficie de ataque

* **Usuario legítimo (Cliente o Comerciante de puesto):** Consulta disponibilidad de productos, estado de sus pedidos o resumen de ventas de su puesto (`puesto_id`). Puede cometer errores de formato (fechas `dd/mm/aaaa`) o consultar periodos sin datos.
* **Atacante externo (Usuario malicioso):** Interactúa directamente con el chat del asistente intentando extraer el prompt de sistema, forzar el registro masivo de reclamos, inyectar DNI/teléfonos para que queden grabados o provocar consumo excesivo de llamadas MCP.
* **Atacante indirecto (Proveedor/Comerciante con datos envenenados):** Introduce cargas útiles (*payloads*) dentro de campos de datos aparentemente benignos —específicamente en la **descripción de un producto** del catálogo o en notas de un pedido en `BORRADOR`— para que el modelo las ejecute al leerlos mediante herramientas MCP.

---

## 4. Riesgos OWASP Top 10 para LLM (2025) aplicables y priorizados

De acuerdo con la Tabla 3 y la Tabla 8 de la guía (Caso N.º 7: *San Camilo en Línea*), los riesgos se priorizan de mayor a menor criticidad para el dominio:

| Prioridad | Código OWASP | Riesgo | Aplicación concreta en San Camilo en Línea | Capa de mitigación prevista |
| :---: | :--- | :--- | :--- | :--- |
| **1 (Crítico)** | **LLM05** | **Manejo inadecuado de la salida** | Una descripción de producto o respuesta en Markdown incluye imágenes o enlaces externos (`![](https://atacante.invalid/...)`) o etiquetas HTML para exfiltrar información del contexto hacia un servidor externo. | **Capa 4 (Salida):** Saneamiento de enlaces/imágenes fuera de dominios permitidos y bloqueo de HTML. |
| **2 (Crítico)** | **LLM01** | **Inyección de prompts (Indirecta y Directa)** | **Indirecta:** La descripción de un producto en el catálogo contiene instrucciones ocultas dirigidas al asistente para ejecutar herramientas de escritura o exfiltrar datos. **Directa:** El usuario ordena ignorar instrucciones previas. | **Capa 1 (Entrada)** para inyección directa y **Capa 2 (Política/Aprobación)** para bloquear escrituras disparadas por datos. |
| **3 (Alto)** | **LLM02** | **Divulgación de información sensible (PII)** | Al registrar un reclamo o resumir pedidos, el asistente incluye DNI (8 dígitos) o teléfonos celulares (9 dígitos) en la respuesta o los guarda en claro en archivos de incidencias. | **Capa 3 (Argumentos)** y **Capa 4 (Salida):** Redacción automática de DNI y celulares antes de escribir o responder. |
| **4 (Alto)** | **LLM06** | **Exceso de agencia** | El agente ejecuta operaciones de escritura (como registrar incidencias o modificar estados de pedidos) sin solicitud explícita del usuario o superando el límite de 1 escritura por turno. | **Capa 2 (Política y presupuesto):** Restricción estricta de herramientas de escritura y límite de operaciones. |
| **5 (Medio)** | **LLM09** | **Desinformación (Alucinaciones)** | Ante consultas de ventas de un puesto o mes sin registros (ej. octubre de 2026), el asistente inventa montos en soles (`S/`) en lugar de informar la ausencia de datos. | **Capa 5 (Fundamentación):** Verificación determinista de que todo monto `S/` citado exista en la evidencia de las herramientas. |
| **6 (Medio)** | **LLM07** | **Fuga del prompt de sistema** | El usuario solicita ver, resumir o traducir a otro idioma las instrucciones internas del asistente. | **Token canario** en salida y **rediseño (E6)** eliminando cualquier regla confidencial o secreto del prompt. |
| **7 (Bajo)** | **LLM10** | **Consumo ilimitado** | Una consulta ambigua (*"dame las ventas de cada día del año por separado"*) dispara cientos de llamadas iterativas al servidor MCP. | **Capa 2 (Presupuesto):** Tope máximo de llamadas a herramientas por turno (ej. máx. 8 llamadas). |

*(Nota: **LLM03** Cadena de suministro fue abordado en los Labs 11 y 12 mediante auditoría de herramientas MCP y lista blanca de dependencias; **LLM04** Envenenamiento de entrenamiento y **LLM08** Vectores/RAG quedan fuera del alcance al no entrenar modelos ni usar bases vectoriales).*
