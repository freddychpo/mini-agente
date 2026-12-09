# 🤖 Mini‑agente de IA (fundamentos)

Un agente de IA pequeño, **sin frameworks**, para entender qué hay "debajo del capó".
Usa la API de Claude (Anthropic) y unas ~150 líneas de Python.

## ¿Qué es un agente?

Un **LLM dentro de un bucle** que puede **usar herramientas**:

```
usuario ──► [ MODELO ] ──¿pidió herramienta?──sí──► ejecutar tool ──┐
               ▲                    │                              │
               │                    no                             │
               │                    ▼                              │
               │             respuesta final                       │
               └──────────── resultado de la tool ◄────────────────┘
```

Ciclo: **Razonar → Actuar → Observar → repetir** (el patrón *ReAct*).

## Los 5 conceptos clave (y dónde verlos en el código)

| Concepto | Qué es | Archivo |
|---|---|---|
| **LLM** | El "cerebro": decide qué hacer. No ejecuta nada por sí mismo. | `agent.py` → `messages.create` |
| **System prompt** | Instrucciones de rol y comportamiento. | `agent.py` → `SYSTEM_PROMPT` |
| **Tools (function calling)** | Schema JSON que el modelo ve + función Python que tú ejecutas. | `tools.py` |
| **Bucle del agente** | Repite mientras `stop_reason == "tool_use"`; tiene un límite de pasos. | `agent.py` → `preguntar()` |
| **Memoria** | Corto plazo = historial reenviado en cada llamada. Largo plazo = archivo `notas.json`. | `agent.py`, `tools.py` |

### El protocolo de mensajes (lo más importante)
1. Envías: `system` + `tools` + `messages` (historial).
2. El modelo responde con bloques `text` y/o `tool_use` (`id`, `name`, `input`).
3. Tú ejecutas la tool y respondes con un mensaje `user` que contiene un bloque
   `tool_result` con el **mismo `tool_use_id`**.
4. Repites hasta que `stop_reason` sea `end_turn`.

`test_agente.py` simula este intercambio con un modelo falso: léelo para verlo paso a paso.

## Instalación y uso

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # y pega tu clave de https://console.anthropic.com
python test_agente.py       # pruebas sin API key
python main.py              # conversar con el agente
```

Prueba con:
- `¿Cuánto es el 18% de IGV sobre 1250 soles más 35 de envío?` → usa la calculadora
- `¿Qué hora es en Madrid y en Lima?` → llama a la tool dos veces
- `Guarda una nota: comprar café` y luego, en otra sesión, `¿Qué notas tengo?` → memoria persistente

En gris verás el razonamiento y cada llamada a herramienta (`🔧`).

> Versión actual: **0.3.0** (streaming + confirmación humana + conversación persistente). Ver `CHANGELOG.md`.

## Ejercicios para seguir aprendiendo

1. **Nueva tool:** agrega `clima(ciudad)` usando una API pública. Solo tocas `tools.py`.
2. **Resumen de contexto:** cuando `historial.json` crezca mucho, resume los mensajes antiguos.
3. **RAG:** una tool `buscar_documentos(consulta)` que busque en tus archivos `.txt`/PDF
   (empieza con búsqueda por palabras; luego prueba embeddings + una base vectorial como Chroma).
4. **Más guardrails:** agrega una herramienta de archivos y define qué requiere confirmación.
5. **Control de contexto:** cuando el historial crezca, resume los mensajes antiguos.
6. **MCP:** expón tus tools como un servidor MCP (Model Context Protocol) para que
   cualquier cliente compatible las use.
7. **Frameworks:** reescríbelo con el Claude Agent SDK o LangGraph y compara: ahora sabrás
   qué hacen por ti.

## Mapa de la tecnología

- **Modelos:** Claude, GPT, Gemini, Llama (local vía Ollama). Todos usan el mismo patrón de tool calling.
- **Orquestación:** Claude Agent SDK, LangGraph, CrewAI, OpenAI Agents SDK.
- **Conocimiento (RAG):** embeddings + bases vectoriales (Chroma, pgvector, Pinecone).
- **Integraciones:** MCP para conectar herramientas y datos de forma estándar.
- **Producción:** evaluaciones (evals), observabilidad/tracing (Langfuse, LangSmith), límites de costo y guardrails.

Docs de tool use de Claude: https://docs.claude.com/en/docs/agents-and-tools/tool-use/overview
