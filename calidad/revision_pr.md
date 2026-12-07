# Lista de verificación para revisar código asistido por IA

- [ ] El cambio implementa SOLO la tarea pedida y coincide con `spec.md` (criterios de aceptación).
- [ ] Las pruebas se escribieron antes y fallaban; ninguna prueba existente fue modificada.
- [ ] Reutiliza funciones del proyecto (`liquidar_puesto`, etc.) en lugar de duplicar reglas de negocio.
- [ ] Ninguna dependencia nueva fuera de la lista aprobada (`calidad/dependencias_aprobadas.txt`).
- [ ] Sin `shell=True`, `eval`, `exec`, rutas o SQL armados con datos externos, ni secretos.
- [ ] El equipo entiende y puede explicar cada línea (si no, no se fusiona).
- [ ] Compuertas de calidad en verde en la integración continua (`calidad.yml`).
- [ ] El commit indica la asistencia de IA (por ejemplo, `Asistencia-IA: ...` o nota en el PR).
