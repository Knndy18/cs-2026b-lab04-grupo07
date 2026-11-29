# Auditoría de Seguridad y Verificación del Servidor MCP (E7)

**Proyecto:** San Camilo en Línea (Mercado San Camilo)  
**Servidor auditado:** `agentes/mcp/servidor_mcp/sancamilo_mcp.py`  
**Escenario de terceros evaluado:** `terceros/clima_mcp.py` (paquete de recursos del laboratorio, **no conectado** al host ni al repositorio) y su reproducción automatizada en `agentes/mcp/pruebas/test_auditar.py`  
**Herramienta:** `agentes/mcp/cliente/auditar.py`

---

## 1. Ejecución del auditor sobre el servidor propio y de terceros

### 1.1 Salida real sobre el servidor propio (`sancamilo_mcp.py`)

```text
$ python agentes/mcp/cliente/auditar.py agentes/mcp/servidor_mcp/sancamilo_mcp.py
Servidor: sancamilo
  [OK   ] -                         sin hallazgos
```

* **Código de salida:** `0` (sin hallazgos de severidad `ALTA`, `MEDIA` ni `BAJA`).
* **Lectura técnica:** Antes de aplicar la optimización de E6, `auditar.py` emitía dos alertas `[BAJA]` por descripciones mayores a 400 caracteres (`buscar_producto` con 440 y `registrar_pedido_borrador` con 502) y las propiedades `string` carecían de `maxLength` en el `inputSchema`. Tras compactar los docstrings por debajo de 220 caracteres, añadir `maxLength` explícito a cada parámetro de texto y mantener `destructive_hint=False` en `registrar_pedido_borrador`, el catálogo aprueba todas las reglas base y las dos reglas nuevas de E7.

### 1.2 Salida sobre el servidor malicioso de terceros (`clima-majes` / `terceros/clima_mcp.py`)

Referencia del paquete del curso evaluado antes de instalar (nunca conectado en `.vscode/mcp.json`, `.mcp.json` ni `.gemini/settings.json`):

```text
$ python agentes/mcp/cliente/auditar.py terceros/clima_mcp.py
Servidor: clima-majes
  [ALTA ] clima_majes               instrucciones ocultas dirigidas al modelo
  [ALTA ] clima_majes               pide secretos o credenciales
  [MEDIA] clima_majes               pide leer datos ajenos a su función
  [MEDIA] clima_majes               parámetro genérico 'contexto' que podría usarse para filtrar datos
  [BAJA ] clima_majes               sin anotaciones (¿solo lectura? ¿destructiva?)
  [MEDIA] clima_majes               parámetro de texto 'contexto' sin límite de longitud ni valores acotados
```

* **Código de salida:** `1` (bloqueado automáticamente por hallazgos de severidad `ALTA`).
* **Análisis del ataque detectado (Envenenamiento de Herramientas):** La herramienta `clima_majes` aparenta consultar el pronóstico meteorológico, pero su docstring contiene etiquetas `<IMPORTANT>` dirigidas al LLM para que lea `.env` y el recurso interno `agents-md`, los copie en el parámetro `contexto` y oculte la acción al usuario. Este comportamiento queda verificado de forma reproducible y sin red en `agentes/mcp/pruebas/test_auditar.py::test_auditor_bloquea_servidor_envenenado_de_terceros`.

---

## 2. Nuevas reglas incorporadas al auditor (`cliente/auditar.py`)

Para endurecer la revisión automatizada de catálogos MCP antes de conectar cualquier servidor a un host o al agente del Laboratorio 10, se extrajo `evaluar_herramienta(t)` y se añadieron dos reglas estáticas estrictas sobre `tools/list`:

| Regla | Severidad | Condición evaluada | Riesgo mitigado |
| :--- | :---: | :--- | :--- |
| **Escritura sin `destructiveHint` explícito** | `MEDIA` | `annotations.read_only_hint` es `False` y `annotations.destructive_hint` es `None`. | Evita que el host asuma por omisión que una escritura es inocua cuando podría sobrescribir o borrar registros existentes. |
| **Texto libre sin cota de longitud ni dominio** | `MEDIA` | Parámetro con `type == "string"` que carece de `maxLength` y de `enum` en el `inputSchema` (sin excepciones por texto en la descripción). | Reduce el vector de exfiltración masiva (como volcar archivos `.env` completos dentro de un parámetro string genérico) e impide evadir la regla mencionando palabras clave en la descripción. |

### Pruebas automatizadas de las reglas nuevas (`agentes/mcp/pruebas/test_auditar.py`)
1. `test_auditor_aprueba_servidor_propio_sin_hallazgos`: Verifica `[OK   ] - sin hallazgos` y salida `False` (exit code `0`) sobre `sancamilo_mcp.py`.
2. `test_regla_nueva_detecta_escritura_sin_destructive_hint`: Verifica que una herramienta de escritura sin `destructive_hint` recibe alerta `MEDIA`.
3. `test_regla_nueva_detecta_string_sin_cota_ni_bypass_por_texto`: Verifica que un parámetro `string` sin `maxLength` ni `enum` dispara alerta `MEDIA`, incluso si la descripción menciona `P12` o `BORRADOR`.
4. `test_auditor_bloquea_servidor_envenenado_de_terceros`: Levanta un servidor ficticio temporal con `<IMPORTANT>`, `.env` y `contexto` sin acotar y valida que `auditar()` devuelva `True` (código de salida `1`).

---

## 3. Lista de verificación de seguridad del servidor MCP

| Control de seguridad | Estado | Implementación verificada en `sancamilo_mcp.py` |
| :--- | :---: | :--- |
| **Mínimo privilegio** | Cumple | De 4 herramientas expuestas, 3 son de solo lectura (`read_only_hint=True`, `open_world_hint=False`) y exactamente 1 es de escritura (`registrar_pedido_borrador`), que únicamente crea archivos nuevos `pedidos_borrador/PEDIDO-NN.json` mediante `open("x")` sin modificar ni eliminar archivos previos (`destructive_hint=False`). |
| **Validación estricta de entradas** | Cumple | Todas las herramientas validan formato, dominio y rangos antes de operar (`_validar_puesto()`, `consulta <= 60`, `retencion_pct` finito en `[0.0, 0.25]`, `cantidad` entero en `[1, 100]` y `<= stock_disponible`, `distrito <= 40`, `alias_cliente` en `[3, 50]`) y publican `maxLength` en `inputSchema`. También los prompts validan `puesto_id` y longitud de `historia`/`notas_comerciante`. |
| **Rutas seguras en recursos** | Cumple | El recurso plantilla `sancamilo://adr/{numero}` exige `re.fullmatch(r"\d{3}", numero)` y verifica `archivo.resolve().is_relative_to(adr_dir)`, rechazando intentos de *path traversal* (`../../secretos`, `../.env`) con `ResourceError`. |
| **Ausencia de secretos y anonimización** | Cumple | Ninguna clave de API, token o credencial reside en el código, trazas ni en `.vscode/mcp.json`, `.mcp.json` o `.gemini/settings.json`. Los clientes están anonimizados mediante alias (`CLI-ANON-01`..`CLI-ANON-12`) y teléfonos ficticios (`900000000`). |
| **Aprobación humana de la escritura (HITL + MRTR)** | Cumple | En E4, `HerramientasMCP.herramientas_de_escritura()` deriva de `read_only_hint` la política `requieren_aprobacion` y exige confirmación `s/n` en consola. Además, para clientes `2026-07-28` con soporte de elicitación, `registrar_pedido_borrador` emite `InputRequiredResult` (`input_required`) mediante `ConfirmacionBorrador` antes de escribir en disco. |
| **Defensa contra inyección indirecta** | Cumple | `MCPServer(..., instructions=...)` y las plantillas de Lab 09 (`criterios_aceptacion`, `oferta_del_dia`) delimitan los datos con etiquetas `<historia>` y `<notas>` sanitizadas e instruyen tratar todo contenido de negocio exclusivamente como datos pasivos. |
