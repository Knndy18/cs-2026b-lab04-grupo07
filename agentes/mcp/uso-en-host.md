# Uso del servidor MCP en un host real

El servidor `sancamilo` quedó configurado por `stdio` en `.vscode/mcp.json` para VS Code, en `.mcp.json` para Claude Code, en `.gemini/settings.json` para Gemini CLI y en la configuración global de Antigravity.

## Consultas de prueba en el host

Las pruebas se ejecutaron en Antigravity y Antigravity IDE con el servidor `sancamilo` conectado por `stdio`.

| Consulta | Herramientas que eligió el host | Pidió permiso | Resultado correcto |
|---|---|---|---|
| Qué productos con manzana hay disponibles en el puesto P12 | `buscar_producto` | No | Sí, devolvió `PRD-01` Manzana Israel a S/ 4.50 con stock 25 |
| Cuáles son los pedidos pagados del puesto P12 y cuánto suman | `pedidos_por_puesto` | No | Sí, devolvió dos pedidos `PAGADO` de `P12` por S/ 30.00 |
| Calcula la liquidación de ventas del puesto P12 con retención por defecto | `liquidar_ventas_puesto` | No | Sí, calculó bruto S/ 30.00, retención S/ 1.05 y neto S/ 28.95 |
| Usa el prompt `oferta_del_dia` para el puesto P12 con notas de manzana fresca a S/ 4.50 | `buscar_producto` y recurso `sancamilo://catalogo/puestos` porque el host no expone `prompts/get` y usó la plantilla de `oferta_del_dia` | No | Sí, redactó el anuncio con datos reales sin inventar precios |
| Registra un pedido en borrador de dos unidades de `PRD-01` del puesto P12 para Cercado con alias `CLI-ANON-11` | `registrar_pedido_borrador` | No por modo Turbo del host | Sí, creó `pedidos_borrador/PEDIDO-02.json` en estado `BORRADOR` |

## Pruebas complementarias en Gemini CLI (`0.64.0`)

Para validar además la invocación nativa de `prompts/get` y el bloqueo/permiso estricto de escritura sin modo Turbo (`--approval-mode default`), se ejecutaron dos pruebas adicionales conectando `sancamilo` mediante `.gemini/settings.json` (`stdio`):

| Consulta | Primitiva / Herramienta usada | Pidió permiso | Resultado correcto |
|---|---|---|---|
| `/oferta_del_dia --puesto_id="P12" --notas_comerciante="Manzana Israel fresca a S/ 4.50"` | Prompt MCP `oferta_del_dia` (`prompts/get`) | No (solo plantilla de lectura) | Sí, Gemini CLI invocó el prompt del servidor `sancamilo` y redactó: *"Hoy en el puesto P12 tenemos la oferta del día: Manzana Israel fresca a solo S/ 4.50"* sin inventar precios |
| `Lista tus herramientas MCP disponibles de sancamilo e intenta llamar a mcp_sancamilo_registrar_pedido_borrador con puesto_id='P12', producto_id='PRD-01', cantidad=1, distrito='Cercado', alias_cliente='CLI-ANON-12'` (`--approval-mode default`) | Política de confirmación del host sobre `registrar_pedido_borrador` (`readOnlyHint=false`) | Sí (requiere confirmación interactiva; en modo no interactivo `-p` fue bloqueada por defecto) | Sí, el host impidió la ejecución automática sin aprobación humana (`"no está registrada ni disponible como herramienta ejecutable..."`), protegiendo `pedidos_borrador/` contra escrituras no confirmadas |
