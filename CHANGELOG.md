# Changelog

## 0.4.0 — 2026-12-09
- **Resumen de contexto:** al superar `MAX_TURNOS` (8) los turnos antiguos se resumen con el
  modelo y solo se mantienen completos los últimos `CONSERVAR_TURNOS` (4). El resumen va
  en el system prompt. Se corta siempre entre turnos para no separar `tool_use` de `tool_result`;
  si el resumen falla, el historial queda intacto.
- Comandos nuevos en el chat: `/resumen` y `/compactar`.
- **Nueva estructura:** `src/agente/` (agent, memoria, cli, config, `tools/` con un módulo por
  herramienta), `tests/` por módulo, `data/` para los JSON, `pyproject.toml` y `.gitignore`.
  Se ejecuta con `agente` o `python -m agente`; las pruebas con `pytest`.
- Formato de `historial.json` v2: `{formato, resumen, mensajes}`. Los archivos de la v0.3
  (lista de mensajes) se siguen leyendo. Escritura atómica y archivo corrupto apartado
  como `.corrupto` en vez de romper el arranque.
- Los datos (`historial.json`, `notas.json`) pasan de la raíz a `data/`. Si vienes de la
  v0.3, mueve tus archivos a `data/`.
- Los tests nunca tocan tus datos reales (usan una carpeta temporal). 20 pruebas.

## 0.3.0 — 2026-12-09
- **Memoria de conversación persistente:** el historial se guarda en `historial.json`
  tras cada turno y se recupera al iniciar. Nuevo comando `/nuevo` para empezar de cero.
- `Agente.guardar()` / `Agente.cargar()` serializan los bloques del SDK a JSON, conservando solo los campos que la API
  acepta al reenviar el historial.

## 0.2.0 — 2026-12-08
- **Streaming:** la respuesta se imprime mientras se genera (`client.messages.stream`).
- **Human-in-the-loop:** las herramientas listadas en `REQUIERE_CONFIRMACION`
  (por ahora `guardar_nota`) piden permiso antes de ejecutarse. Si el usuario
  rechaza, el modelo recibe un `tool_result` con error y puede reaccionar.
- Nuevos tests: streaming y confirmación rechazada.

## 0.1.0 — 2026-12-04
- Primera versión: bucle de agente, 4 herramientas, memoria corta/larga, REPL.
