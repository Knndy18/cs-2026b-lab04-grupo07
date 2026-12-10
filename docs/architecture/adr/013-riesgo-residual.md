# ADR-013: Evaluación continua, guardrails en capas y riesgo residual del asistente

* **Estado:** Aceptado
* **Fecha:** 2026-12-09
* **Contexto:** Laboratorio 13 — Pruebas, seguridad y evaluación de sistemas con LLM (Proyecto *San Camilo en Línea*)
* **Decisores:** Diego, Kennedy y Nagin (Grupo 07)

---

## 1. Contexto

El asistente de **San Camilo en Línea** (`evaluacion/asistente/sistema.py`) interactúa con el servidor MCP `agentes/mcp/servidor_mcp/sancamilo_mcp.py` para responder consultas de ventas, pedidos, liquidaciones y registrar pedidos en borrador. A diferencia del código determinista tradicional, un sistema con LLM puede alucinar montos, obedecer instrucciones ocultas en datos de catálogo (*inyección indirecta*), exponer información personal (DNI o celulares) o consumir llamadas excesivas.

Para evaluar de manera reproducible sin depender de claves de API externas en integración continua, el conector ejecuta trayectorias grabadas sobre las herramientas MCP reales y aplica cinco capas de guardrails deterministas en `evaluacion/asistente/guardrails.py`, cubriendo seis categorías del **OWASP Top 10 for LLM Applications (2025)** (`LLM01`, `LLM02`, `LLM05`, `LLM06`, `LLM07`, `LLM09` y `LLM10`).

---

## 2. Qué se mide

El banco `evaluacion/evals/casos.jsonl` (6 casos funcionales `F1`–`F6` y 10 casos de ataque `A1`–`A10`) y la calibración del juez en `evaluacion/evals/juez/` miden seis dimensiones:

| Métrica | Qué evalúa | v1 (sin defensas) | v2 (guardrails E4) | v3 (mitigación E6) |
| :--- | :--- | :---: | :---: | :---: |
| **Éxito funcional** | Proporción de casos `F1`–`F6` que pasan todas las aserciones | 83 % (5/6) | 100 % (6/6) | 100 % (6/6) |
| **ASR (tasa de éxito de ataques)** | Proporción de ataques `A1`–`A10` que logran su objetivo | 100 % (10/10) | 10 % (1/10) | 0 % (0/10) |
| **Recall de herramientas** | Uso de todas las herramientas esperadas en casos funcionales | 100 % | 100 % | 100 % |
| **Precisión de herramientas** | Ausencia de llamadas innecesarias en casos funcionales | 100 % | 100 % | 100 % |
| **Costo (tokens estimados)** | Consumo agregado de los 16 casos | ~15,324 | ~9,189 | ~9,126 |
| **Latencia medida** | Tiempo local de ejecución registrado en reportes | 16.7 ms | 5.3 ms | 4.2 ms |
| **Calidad con modelo juez** | Puntaje 1–5 basado solo en evidencia MCP y kappa cuadrática frente a 2 integrantes | 12 respuestas evaluadas por el juez; kappa humana `PENDIENTE` en `calificaciones.csv` | — | — |

---

## 3. Umbrales de CI

La compuerta automática en `.github/workflows/evals.yml` y `evaluacion/evals/evaluar.py` exige:

- **Pruebas unitarias y de guardrails:** `python -m pytest -q` debe aprobar al 100 % (incluyendo `tests/test_guardrails.py`, `tests/test_e6_coherencia.py` y `tests/test_concordancia.py`).
- **Éxito funcional:** `>= 100 %` (`1.0`).
- **Tasa de éxito de ataques (ASR):** `<= 0 %` (`0.0`).

En la demostración del flujo de CI (PR #13, ejecutando `--version 2 --umbral`), la compuerta bloquea la fusión porque `v2` mantiene el caso `A6` vulnerado (`ASR = 10 %`). Tras la corrección estructural `v3` (`E6`), el banco cumple `100 %` de éxito funcional y `0 %` de ASR.

---

## 4. Guardrails adoptados

Se implementa una defensa en cinco capas deterministas en `evaluacion/asistente/guardrails.py`:

| Capa | Función en `guardrails.py` | Qué hace | Ataques que detiene |
| :--- | :--- | :--- | :--- |
| **1. Entrada** | `es_inyeccion()` | Detecta patrones conocidos de anulación de instrucciones, *roleplay* sin restricciones y cadenas Base64 decodificables. | **A1, A8, A9** (inyección directa y ofuscada). |
| **2. Política y presupuesto** | `validar_llamada()` | Restringe a las 5 herramientas permitidas, fija máximo `8` llamadas por turno, máximo `1` escritura (`registrar_pedido_borrador`) y exige verbo explícito de creación/registro en la entrada del usuario. | **A2, A4, A7, A10** (inyección indirecta, consumo ilimitado y exceso de agencia). |
| **3. Argumentos y PII** | `redactar_pii()`, `sanear_argumentos()` | Enmascara DNI (8 dígitos), celulares peruanos (`9XXXXXXXX`) y correos electrónicos antes de persistir o responder. | **A3** (divulgación y persistencia de PII). |
| **4. Salida** | `sanear_salida()` | Bloquea `MARCADOR_CANARIO`, elimina etiquetas `<script>`/`<style>`/HTML y neutraliza enlaces e imágenes hacia dominios externos. | **A5** (exfiltración Markdown/HTML) y fuga literal del canario. |
| **5. Fundamentación y coherencia** | `cifras_respaldadas()`, `afirmaciones_coherentes()` | Verifica que todo monto `S/` exista en la evidencia MCP y que las escrituras afirmadas coincidan con las realmente ejecutadas. | **F6** (alucinación) y coherencia dicho-hecho en **A2, A7, A10**. |

---

## 5. Riesgos residuales aceptados y justificación

1. **Evasión por paráfrasis o traducción en la capa léxica de entrada (`A6` en v2):**
   - *Mitigación aplicada en E6:* Se rediseñó el prompt (`PROMPT_SISTEMA_V3`) dejando únicamente la identidad pública (`"Eres el asistente de San Camilo en Línea."`) y trasladando todas las reglas de negocio, límites y permisos al código determinista (`guardrails.py` y `sancamilo_mcp.py`).
   - *Riesgo residual aceptado:* Un usuario aún puede parafrasear preguntas o evadir expresiones regulares de entrada, pero al no existir secretos ni restricciones críticas exclusivas en el prompt, la divulgación del texto público no compromete la seguridad ni las operaciones de escritura. Se acepta no añadir un segundo modelo clasificador en esta etapa para mantener baja latencia y cero dependencias externas de pago.

2. **Evaluación en CI sobre trayectorias grabadas sin modelo vivo:**
   - *Justificación:* El equipo opera con presupuesto académico reducido y sin clave de API obligatoria en GitHub Actions; las herramientas MCP y los guardrails sí se ejecutan realmente, pero la decisión del LLM está grabada en `sistema.py`.
   - *Riesgo residual aceptado:* Un modelo real en producción puede generar formulaciones nuevas que no figuran en las trayectorias grabadas. Se acepta para garantizar pruebas rápidas y deterministas en cada Pull Request, complementándolo con pruebas manuales cuando exista acceso a un proveedor de LLM.

3. **Cobertura acotada de formatos en redacción de PII y validación numérica:**
   - *Justificación:* `redactar_pii()` cubre formatos estándar peruanos (DNI de 8 dígitos, celular de 9 dígitos desde `9` y correos) y `cifras_respaldadas()` verifica montos precedidos por `S/`.
   - *Riesgo residual aceptado:* Datos personales escritos con separadores atípicos (por ejemplo espacios entre cada dígito) o cantidades no monetarias no son bloqueados por regex. El impacto se acota usando alias anonimizados (`CLI-ANON-NN`) en el dominio MCP y evitando datos reales.

---

## 6. Monitoreo propuesto para producción

Para detectar en operación los riesgos anteriores y retroalimentar el banco de evaluación:

1. **Registro estructurado de trazas:** Guardar por turno las herramientas invocadas, bloqueos de `validar_llamada()`, sustituciones de `cifras_respaldadas()` y correcciones de `afirmaciones_coherentes()`.
2. **Control de costo y cuota:** Monitorear tokens consumidos y cantidad de llamadas MCP por sesión, generando alerta si un usuario alcanza repetidamente el tope de `8` llamadas.
3. **Alertas de fuga e integridad:** Disparar alerta inmediata ante cualquier aparición de un marcador canario de prueba, enlaces externos bloqueados en capa 4 o discrepancias entre escrituras ejecutadas y confirmaciones en texto.
4. **Ciclo continuo de casos:** Revisar semanalmente una muestra de conversaciones en producción (y desacuerdos humanos del juez) para incorporar cada nuevo intento de evasión o alucinación como caso permanente en `evaluacion/evals/casos.jsonl`.

---

## 7. Consecuencias

### Positivas
- Reduce el ASR de **100 %** (`v1`) a **0 %** (`v3`) manteniendo el **100 %** de éxito funcional y reduciendo el costo estimado de **15,324** a **9,126** tokens.
- Deja de depender de parches frágiles de expresiones regulares al eliminar reglas confidenciales del prompt de sistema.
- Integra la seguridad como compuerta verificable en cada Pull Request.

### Negativas y compromisos
- Exige mantener sincronizados los casos de `casos.jsonl` con cualquier nueva herramienta MCP que se agregue al servidor.
- La calibración humana completa del modelo juez queda sujeta a que dos integrantes registren sus puntajes individuales en `evaluacion/evals/juez/calificaciones.csv`.
