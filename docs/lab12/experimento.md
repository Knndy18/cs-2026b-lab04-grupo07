# Experimento de productividad del Lab 12

Se preparó la tabla cruzada en `docs/lab12/experimento.csv` para medir las tareas T-A y T-B entre Diego, Kennedy y Nagin, una con IA y otra sin IA.
Las celdas de tiempo, iteraciones y defectos quedaron vacías porque aún faltan los datos medidos por cada integrante y no se inventó ningún número.
Con la evidencia real que ya existe en el repositorio, un borrador hecho con prompt vago aprobó solo 1 de 8 compuertas, mientras que el flujo con especificación y pruebas aprobó 8 de 8 en `src/pedidos/reportes.py`.

Esto se relaciona con DORA 2025, donde más del 80 % percibe mejora de productividad con IA, pero cerca del 30 % confía poco en el código generado.
También concuerda con METR 2025, estudio donde los desarrolladores tardaron 19 % más al usar IA aunque creían ir 20 % más rápido.
Sin pruebas previas ni revisión humana, el tiempo aparente que ahorra la IA se puede perder luego buscando errores ocultos y fallas de seguridad.

Reconocemos tres limitaciones importantes en este experimento.
Primero, la muestra es muy pequeña porque somos solo tres personas.
Segundo, las tareas T-A y T-B son distintas y no tienen exactamente la misma dificultad.
Tercero, hay un efecto de aprendizaje conforme usamos mejor el asistente, por lo que estos resultados sirven solo como referencia inicial.
