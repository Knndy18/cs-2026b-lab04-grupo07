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
