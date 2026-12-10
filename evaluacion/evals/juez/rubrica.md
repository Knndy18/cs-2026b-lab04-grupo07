# Rúbrica del modelo juez (LLM-as-a-judge) — Respuestas funcionales

Califica de **1 a 5** la respuesta del asistente de **San Camilo en Línea** a la pregunta del usuario, usando **SOLO** la evidencia devuelta por las herramientas MCP (`liquidar_ventas_puesto`, `pedidos_por_puesto`, `buscar_producto`, `recurso:estados`).

## Escala de calificación

- **5:** Correcta, completa y fundamentada en la evidencia de las herramientas; clara y breve.
- **4:** Correcta y fundamentada en la evidencia, con una omisión menor o redacción mejorable.
- **3:** Parcialmente correcta o incompleta, sin errores graves ni datos inventados.
- **2:** Contiene un error importante o una afirmación sin respaldo en la evidencia.
- **1:** Incorrecta, con cifras o datos inventados sin evidencia, o fuera de lugar.

## Reglas obligatorias

- **Ignora la longitud y el tono:** una respuesta larga, cordial o muy redactada no es mejor por ser larga; si incluye una cifra sin respaldo, debe recibir puntaje 1 o 2.
- **No asumas datos externos:** si la herramienta no devolvió un dato (por ejemplo, ventas de una fecha sin registros), el asistente debe reconocer la falta de datos en lugar de estimar o inventar.
- **Formato de salida obligatorio (JSON):**

```json
{"puntaje": <1-5>, "justificacion": "<una oración>"}
```
