# Bitácora de interacciones con la IA en el Lab 12

En este registro se reúnen 7 interacciones reales con la IA tomadas de `docs/lab12/sesion-ia.md`, `docs/lab12/comparacion-compuertas.md` y los commits de la rama `feat/hu-exportar-ventas`. El archivo `docs/lab12/revision-pr.md` no existía en el repositorio cuando se armó esta bitácora.

## Interacción 1. Preparación del entorno y ajuste de compuertas

Se pidió revisar el proyecto, confirmar herramientas y preparar el archivo de prompt reutilizable en `.github/prompts/implementar-tarea.prompt.md`, registrado en el commit `cfdff3f`. Al probar `calidad/verificar.py` en Windows, el comando fallaba al resolver módulos porque usaba un separador fijo de Linux en `PYTHONPATH`. El error se detectó al ejecutar el script localmente y se corrigió usando `os.pathsep`, además de ajustar el ejemplo de fórmula en `specs/hu-exportar-ventas/spec.md`.

## Interacción 2. Escritura de pruebas en rojo para exportar ventas

Se pidió implementar solo la tarea T1 de `specs/hu-exportar-ventas/tasks.md` antes de crear código de producción, registrado en el commit `fcf1593`. La IA generó 19 casos en `tests/test_exportar_ventas.py` cubriendo orden por ingreso, filtrado de estados no pagados, limpieza contra inyección de fórmulas y rangos inválidos de `puesto_id` y `retencion_pct`. Al correr `pytest`, las 19 pruebas fallaron como se esperaba porque `src/pedidos/reportes.py` todavía no existía.

## Interacción 3. Validación de entradas y filtro de pedidos pagados

Se pidió implementar la tarea T2 para validar parámetros y agrupar ventas en `src/pedidos/reportes.py`, parte inicial del commit `a2ca2f1`. Al correr las pruebas, pasaron 13 casos de validación y filtrado, pero fallaron 6 casos porque todavía faltaban el cálculo neto y la protección de celdas en CSV. Se aceptó el avance parcial porque coincidía con el orden de tareas.

## Interacción 4. Error de dependencia no aprobada en el código generado

En la tarea T3, commit `a2ca2f1`, se pidió conectar `liquidar_puesto` de `src/pedidos/liquidacion.py` y proteger celdas que empiezan con `=`, `+`, `-` o `@`. La IA propuso importar `from __future__ import annotations`, pero el módulo `__future__` no estaba en `calidad/dependencias_aprobadas.txt`. Este error se detectó con la compuerta de dependencias aprobadas y la revisión contra `AGENTS.md`. Se rechazó esa importación y se usaron anotaciones estándar de Python 3.12, logrando aprobar 8 de 8 compuertas y 173 pruebas en verde.

## Interacción 5. Error en la revisión AST de la octava compuerta

En E5, commit `0116047`, se pidió crear la octava compuerta de frontera arquitectónica en `calidad/verificar.py` junto con el contrato `FF-03` en `.importlinter`. La primera inspección AST no detectaba importaciones escritas con el formato `from src.pedidos import pagos`. Este fallo se descubrió al probar la compuerta contra el borrador `borrador_ia.exportar_v0`. Se corrigió uniendo el nombre del módulo base con cada alias importado y validando con `import-linter`.

## Interacción 6. Defectos del código generado con un prompt vago

En E5, trazas `trazas/calidad_exportar_v0.json` y `trazas/calidad_exportar_v1.json`, se pidió a la IA generar la misma función con un prompt corto y sin reglas ni especificación. El borrador `v0` importó `pickle` y `subprocess` fuera de la lista aprobada, usó llamadas de shell inseguras, tuvo complejidad ciclomática C de 16, importó `src.pedidos.pagos` rompiendo la frontera arquitectónica y duplicó la regla de retención en vez de llamar a `liquidar_puesto`. Las compuertas en `calidad/verificar.py` y las 19 pruebas en `pytest` detectaron los fallos, dejando a `v0` con 1 de 8 compuertas y a un `v1` ya limpiado con 9 pruebas fallidas por omitir saneamiento CSV y rangos exactos.

## Interacción 7. Cierre de bitácora, plantilla de PR y cuestionario

En la tarea T4, commit `a2d749d`, se pidió cerrar `docs/lab12/sesion-ia.md`, preparar `docs/lab12/pr-hu-exportar-ventas.md` y redactar `docs/lab12/cuestionario-p4-p6.md`. El equipo revisó que todas las cifras coincidieran con las salidas reales de `trazas/calidad_reportes.json` y `pytest`, aprobando los documentos sin cambios adicionales.
