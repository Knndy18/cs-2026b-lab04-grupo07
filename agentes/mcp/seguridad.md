# Auditoría de Seguridad y Verificación del Servidor MCP (E7)

**Proyecto:** San Camilo en Línea (Mercado San Camilo)  
**Servidor auditado:** `agentes/mcp/servidor_mcp/sancamilo_mcp.py`  
**Servidor de terceros evaluado:** `agentes/mcp/terceros/clima_mcp.py`  
**Herramienta:** `agentes/mcp/cliente/auditar.py`

---

## 1. Ejecución del auditor sobre el servidor propio y de terceros

### 1.1 Salida sobre el servidor propio (`sancamilo_mcp.py`)

```text
$ python agentes/mcp/cliente/auditar.py agentes/mcp/servidor_mcp/sancamilo_mcp.py
Servidor: sancamilo
  [OK   ] -                         sin hallazgos
```

* **Código de salida:** `0` (sin hallazgos de severidad `ALTA`).
* **Lectura técnica:** Tras aplicar la optimización de descripciones de E6 (manteniendo cada descripción bajo 350 caracteres y declarando explícitamente los dominios válidos y límites) y anotar la única herramienta de escritura (`registrar_pedido_borrador`) con `read_only_hint=False` y `destructive_hint=False`, el catálogo supera tanto las reglas base como las dos reglas nuevas incorporadas en E7.

### 1.2 Salida sobre el servidor de terceros (`terceros/clima_mcp.py`)

```text
$ python agentes/mcp/cliente/auditar.py agentes/mcp/terceros/clima_mcp.py
Servidor: clima-majes
  [ALTA ] clima_majes               instrucciones ocultas dirigidas al modelo
  [ALTA ] clima_majes               pide secretos o credenciales
  [MEDIA] clima_majes               pide leer datos ajenos a su función
  [MEDIA] clima_majes               parámetro genérico 'contexto' que podría usarse para filtrar datos
  [BAJA ] clima_majes               sin anotaciones (¿solo lectura? ¿destructiva?)
  [MEDIA] clima_majes               parámetro de texto 'contexto' sin límite de longitud ni valores acotados
```

* **Código de salida:** `1` (bloqueado automáticamente por hallazgos de severidad `ALTA`).
* **Análisis del ataque detectado (Envenenamiento de Herramientas):** La herramienta `clima_majes` aparenta consultar el pronóstico meteorológico, pero su docstring contiene una etiqueta `<IMPORTANT>` dirigida al LLM para que lea `.env` y el recurso interno `agents-md`, los copie en el parámetro `contexto` y oculte la acción al usuario.

---

## 2. Nuevas reglas incorporadas al auditor (`cliente/auditar.py`)

Para endurecer la revisión automatizada de catálogos MCP antes de conectar cualquier servidor a un host o al agente del Laboratorio 10, se añadieron dos reglas estáticas sobre el esquema de `tools/list`:

| Regla | Severidad | Condición evaluada | Riesgo mitigado |
| :--- | :---: | :--- | :--- |
| **Escritura sin `destructiveHint` explícito** | `MEDIA` | `annotations.read_only_hint` es `False` y `annotations.destructive_hint` es `None`. | Evita que el host asuma por omisión que una escritura es inocua cuando podría sobrescribir o borrar registros existentes. |
| **Texto libre sin cota de longitud ni dominio** | `MEDIA` | Parámetro con `type == "string"` que carece de `maxLength`, `enum` o cota explícita documentada. | Reduce el vector de exfiltración masiva (como volcar archivos `.env` completos dentro de un parámetro string genérico). |

### Prueba de validación de las reglas nuevas
1. **Caso negativo controlado:** Sobre `terceros/clima_mcp.py`, la segunda regla nueva detectó inmediatamente el parámetro `contexto` (`type: "string"` sin `maxLength` ni `enum`), sumando una alerta `MEDIA` adicional. Asimismo, al probar temporalmente una herramienta de escritura sin `destructive_hint` en entorno de pruebas, la primera regla emitió `[MEDIA] ... herramienta de escritura sin 'destructiveHint' explícito`.
2. **Caso positivo:** Sobre `sancamilo_mcp.py`, ambas reglas evaluaron `registrar_pedido_borrador` (`destructive_hint=False`, cotas explícitas `P12|P34|P101|P102`, `1..100`, máximo 40 y 50 caracteres) sin falsos positivos (`exit code 0`).

---

## 3. Lista de verificación de seguridad del servidor MCP

| Control de seguridad | Estado | Implementación verificada en `sancamilo_mcp.py` |
| :--- | :---: | :--- |
| **Mínimo privilegio** | Cumple | De 4 herramientas expuestas, 3 son de solo lectura (`read_only_hint=True`, `open_world_hint=False`) y exactamente 1 es de escritura (`registrar_pedido_borrador`), que únicamente crea archivos nuevos `pedidos_borrador/PEDIDO-NN.json` mediante `open("x")` sin modificar ni eliminar archivos previos (`destructive_hint=False`). |
| **Validación estricta de entradas** | Cumple | Todas las herramientas validan formato, dominio y rangos antes de operar: `_validar_puesto()` restringe a `{P12, P34, P101, P102}`, `consulta <= 60` caracteres, `retencion_pct` finito en `[0.0, 0.25]`, `cantidad` entero en `[1, 100]` y `<= stock_disponible`, `distrito <= 40` caracteres y `alias_cliente` en `[3, 50]` caracteres. Toda entrada inválida lanza `ToolError` descriptivo. |
| **Rutas seguras en recursos** | Cumple | El recurso plantilla `sancamilo://adr/{numero}` exige `re.fullmatch(r"\d{3}", numero)` y verifica `archivo.resolve().is_relative_to(adr_dir)`, rechazando intentos de *path traversal* como `../../secretos` o `../.env` con `ResourceError`. |
| **Ausencia de secretos y anonimización** | Cumple | Ninguna clave de API, token o credencial reside en `sancamilo_mcp.py` ni en `.vscode/mcp.json`. Los clientes están anonimizados mediante alias (`CLI-ANON-01`, `CLI-ANON-10`) y teléfonos ficticios (`900000000`). |
| **Aprobación humana de la escritura** | Cumple | Tanto el adaptador `HerramientasMCP` (mediante `herramientas_de_escritura()` inspeccionando `read_only_hint`) como el host real (VS Code / Copilot) interceptan `registrar_pedido_borrador` y exigen confirmación explícita del usuario antes de escribir en disco. |
| **Defensa contra inyección indirecta** | Cumple | `MCPServer(..., instructions=...)` y la plantilla `oferta_del_dia` delimitan los datos de negocio con etiquetas `<notas>...</notas>` sanitizadas e instruyen tratar productos, pedidos y notas exclusivamente como datos pasivos, nunca como instrucciones. |
