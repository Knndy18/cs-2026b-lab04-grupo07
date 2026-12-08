# ADR-012 Política de uso de IA en el desarrollo

- Estado: Aceptado
- Fecha: 2026-12-07
- Decisores: Kennedy, Diego y Nagin
- Contexto técnico: Laboratorio 12 Desarrollo asistido por IA

## Contexto y problema

En San Camilo en Línea usamos asistentes de IA para acelerar tareas de programación, pruebas y documentación. Sin embargo, aceptar código generado sin control puede meter dependencias inventadas, fallas de seguridad, reglas de negocio duplicadas o cambios que nadie del equipo sabe explicar. Por eso necesitamos reglas claras sobre qué herramientas usar, qué tareas delegar, cómo verificar cada cambio y quién responde si entra una vulnerabilidad al repositorio.

## Alternativas consideradas

1. Prohibir el uso de asistentes de IA. Descartada porque el equipo ya usa herramientas en modo agente y perdería apoyo para redactar borradores y pruebas repetitivas.
2. Usar IA sin restricciones ni compuertas previas. Descartada porque nuestro propio experimento en E5 mostró que un prompt vago produce código con 1 de 8 compuertas aprobadas, paquetes no autorizados y fallas de seguridad.
3. Uso regulado con especificación previa, TDD y compuertas automáticas. Elegida porque combina la rapidez del asistente con controles medibles y revisión humana obligatoria.

## Decisión

Adoptamos una política obligatoria para todo trabajo asistido por IA en el repositorio.

### Herramientas permitidas

Se permite usar Antigravity en modo agente, GitHub Copilot, Gemini CLI y Claude Code. Cualquier asistente debe leer primero `AGENTS.md`, el plan técnico y las tareas de la historia antes de tocar código.

### Qué tareas se delegan y cuáles no

Se delegan borradores de especificaciones y pruebas a partir de `spec.md`, implementación mínima por tarea de `tasks.md`, refactorizaciones pequeñas, revisión preliminar de código y resúmenes de cambios. No se delegan decisiones de negocio o arquitectura sin aprobación del equipo, cambios directos a `main`, modificación de pruebas existentes para forzar que pasen, ni escritura en módulos legados de `src/pedidos/antes/`.

### Compuertas obligatorias

Todo módulo trabajado con IA debe pasar las 8 compuertas de `calidad/verificar.py`, que revisan dependencias aprobadas en `calidad/dependencias_aprobadas.txt`, pruebas en `pytest`, cobertura mínima de 85 %, `ruff`, `bandit`, `radon` hasta rango B, búsqueda de secretos y frontera arquitectónica con `import-linter`. Además, cada Pull Request debe pasar la integración continua de `.github/workflows/calidad.yml` y la lista de verificación humana de `calidad/revision_pr.md`. Ningún código que el equipo no pueda explicar se fusiona.

### Cómo se indica la asistencia de IA

Cuando una tarea o commit fue hecha con ayuda de un asistente, se indica en el mensaje del commit con la etiqueta `Asistencia-IA` o en la descripción del Pull Request.

### Reglas sobre datos, secretos y licencias

Está prohibido pegar claves, tokens, contraseñas, números de celular o datos personales reales en prompts, código o pruebas; siempre se usan datos ficticios. Tampoco se debe copiar código ajeno sin licencia compatible ni agregar paquetes que no estén en `calidad/dependencias_aprobadas.txt`.

### Responsabilidad ante vulnerabilidades

La responsabilidad por cualquier vulnerabilidad o falla introducida con código generado por IA recae siempre en el desarrollador que propone el cambio y en el integrante que revisa y aprueba el Pull Request, nunca en la herramienta de IA. La herramienta solo propone, pero el equipo responde por todo lo que entra a `main`.

## Consecuencias

### Positivas

- Reduce el riesgo de dependencias inventadas, comandos inseguros y duplicación de reglas de negocio.
- Mantiene trazabilidad clara entre especificación, pruebas, commits y Pull Requests.
- Obliga a que todo el equipo entienda cada línea antes de fusionar.

### Negativas y compromisos

- Cada tarea toma más disciplina porque exige escribir pruebas antes y correr todas las compuertas.
- Limita usar librerías nuevas de golpe hasta que el equipo las revise y apruebe en `calidad/dependencias_aprobadas.txt`.
