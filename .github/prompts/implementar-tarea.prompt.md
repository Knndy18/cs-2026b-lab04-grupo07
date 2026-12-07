---
description: Implementa UNA tarea de specs/<hu>/tasks.md con TDD y compuertas de calidad
---
Lee `AGENTS.md` y los archivos `specs/${input:hu}/spec.md`, `specs/${input:hu}/plan.md` y `specs/${input:hu}/tasks.md`.
Implementa SOLO la tarea `${input:tarea}`:
1. Si la tarea es de pruebas, escríbelas cubriendo los criterios Gherkin (con soporte de variable `MODULO` si aplica) y verifica que FALLAN en rojo antes del código de producción. Si es de código, escribe lo mínimo necesario reutilizando las funciones del dominio indicadas en `plan.md`.
2. Ejecuta `python -m pytest -q` y `python calidad/verificar.py src.pedidos.reportes`.
3. No agregues dependencias fuera de `calidad/dependencias_aprobadas.txt`; no modifiques pruebas existentes para forzar que pasen; no uses `shell=True`, `eval`, `exec`, `pickle` ni datos personales o claves reales.
4. Termina con: archivos cambiados, por qué, salida real de las compuertas y dudas o riesgos para revisión humana.
