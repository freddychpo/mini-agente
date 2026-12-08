# Changelog

## 0.2.0 — 2026-12-08
- **Streaming:** la respuesta se imprime mientras se genera (`client.messages.stream`).
- **Human-in-the-loop:** las herramientas listadas en `REQUIERE_CONFIRMACION`
  (por ahora `guardar_nota`) piden permiso antes de ejecutarse. Si el usuario
  rechaza, el modelo recibe un `tool_result` con error y puede reaccionar.
- Nuevos tests: streaming y confirmación rechazada.

## 0.1.0 — 2026-12-04
- Primera versión: bucle de agente, 4 herramientas, memoria corta/larga, REPL.
