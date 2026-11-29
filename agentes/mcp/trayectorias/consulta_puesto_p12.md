# Trayectoria del agente con MCP

## Consulta de negocio

El agente recibió la tarea de revisar los estados del pedido, buscar manzanas disponibles en el puesto `P12`, consultar los pedidos pagados y su liquidación, y crear un pedido borrador de dos unidades de `PRD-01` para `Cercado` con alias `CLI-ANON-10`.

## Pasos ejecutados

| Paso | Acción | Resultado observado |
|---|---|---|
| 1 | `leer_recurso` con `sancamilo://pedidos/estados` | Leyó las reglas de estados y tarifas de delivery |
| 2 | `buscar_producto` en `P12` con texto `Manzana` | Encontró `PRD-01` Manzana Israel a S/ 4.50 con stock 25 |
| 3 | `pedidos_por_puesto` en `P12` con estado `ENVIADO` | Recibió error porque `ENVIADO` no existe y el servidor indicó los valores válidos |
| 4 | `pedidos_por_puesto` en `P12` con estado `PAGADO` | El agente corrigió el argumento y obtuvo dos pedidos por S/ 30.00 |
| 5 | `liquidar_ventas_puesto` para `P12` | Recibió salida estructurada con bruto S/ 30.00, retención S/ 1.05 y neto S/ 28.95 |
| 6 | `registrar_pedido_borrador` para `PRD-01` | La política pidió aprobación humana, recibió `s` y creó `pedidos_borrador/PEDIDO-03.json` (preservando `PEDIDO-01.json` y `PEDIDO-02.json`) |

## Registro del error corregido

En el paso 3 el agente envió `estado` igual a `ENVIADO`. El servidor respondió con `isError` verdadero y el mensaje `Estado desconocido 'ENVIADO'` junto con la lista `BORRADOR`, `CONFIRMADO`, `PAGADO`, `CANCELADO`. El adaptador `HerramientasMCP` antepuso `ERROR:` al texto y en el paso 4 el agente corrigió la llamada a `PAGADO`.

## Archivos generados

- Trayectoria de decisiones en `agentes/mcp/trayectorias/consulta_puesto_p12.json`
- Traza del agente en `agentes/mcp/trazas/agente_mcp.jsonl`
- Tráfico completo JSON-RPC capturado por el espía en `agentes/mcp/trazas/mcp_trafico.jsonl`
- Borrador creado en la ejecución inicial (`PEDIDO-01.json`) y en la revalidación post-optimización (`pedidos_borrador/PEDIDO-03.json`)
