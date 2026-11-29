# Evidencias con MCP Inspector

Para abrir la herramienta visual desde la raíz del proyecto se ejecuta este comando

```bash
npx @modelcontextprotocol/inspector python agentes/mcp/servidor_mcp/sancamilo_mcp.py
```

## Catálogo

Aquí se observa el servidor `sancamilo` conectado en MCP Inspector (`v0.15.0`) por `stdio` con la vista `List Tools` desplegada (iniciando por `buscar_producto` y `pedidos_por_puesto` junto a sus descripciones de parámetros y valores válidos; las 4 herramientas, 3 recursos y 2 prompts se verifican además en `explorar.py` y `test_servidor_mcp.py`).

![catalogo](capturas/inspector-catalogo.png)

## Llamada correcta

Aquí se ejecuta `liquidar_ventas_puesto` con `puesto_id` igual a `P12`. El servidor responde sin error y entrega los montos en la salida estructurada.

![llamada correcta](capturas/inspector-llamada-correcta.png)

## Llamada con error

Aquí se ejecuta `pedidos_por_puesto` con un estado inválido como `ENVIADO`. El servidor marca la respuesta con error y devuelve la lista de estados válidos para poder corregirla.

![llamada con error](capturas/inspector-llamada-error.png)
