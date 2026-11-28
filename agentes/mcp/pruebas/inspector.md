# Evidencias con MCP Inspector

Para abrir la herramienta visual desde la raíz del proyecto se ejecuta este comando

```bash
npx @modelcontextprotocol/inspector python agentes/mcp/servidor_mcp/sancamilo_mcp.py
```

## Catálogo

Aquí se muestran las cuatro herramientas, los tres recursos y los dos prompts del servidor `sancamilo`. Cada descripción explica qué hace la función y qué valores acepta sin tener que leer el código.

![catalogo](capturas/inspector-catalogo.png)

## Llamada correcta

Aquí se ejecuta `liquidar_ventas_puesto` con `puesto_id` igual a `P12`. El servidor responde sin error y entrega los montos en la salida estructurada.

![llamada correcta](capturas/inspector-llamada-correcta.png)

## Llamada con error

Aquí se ejecuta `pedidos_por_puesto` con un estado inválido como `ENVIADO`. El servidor marca la respuesta con error y devuelve la lista de estados válidos para poder corregirla.

![llamada con error](capturas/inspector-llamada-error.png)
