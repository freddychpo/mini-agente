# 🤖 Mini‑agente de IA (fundamentos)

Un agente de IA pequeño, **sin frameworks**, para entender qué hay "debajo del capó".
Usa la API de Claude (Anthropic) y poco código Python, repartido en módulos cortos.

> Versión actual: **0.4.0**. Streaming, confirmación humana, conversación persistente
> y **resumen de contexto**. Ver `CHANGELOG.md`.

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

## Estructura del proyecto

```
mini-agente/
├── src/agente/
│   ├── agent.py          # el bucle del agente (+ compactación de contexto)
│   ├── memoria.py        # guardar/cargar historial, turnos, transcripción
│   ├── cli.py            # el chat en terminal
│   ├── config.py         # modelo, rutas y límites
│   └── tools/            # una herramienta (o familia) por archivo
│       ├── __init__.py   # registro + ejecutar_tool()
│       ├── calculadora.py
│       ├── hora.py
│       └── notas.py
├── tests/                # pruebas sin API key (modelo falso en fakes.py)
├── data/                 # historial.json y notas.json (no se sube a git)
├── pyproject.toml
└── CHANGELOG.md
```

## Los conceptos clave (y dónde verlos en el código)

| Concepto | Qué es | Dónde |
|---|---|---|
| **LLM** | El "cerebro": decide qué hacer. No ejecuta nada por sí mismo. | `agent.py` → `_llamar_modelo` |
| **System prompt** | Instrucciones de rol y comportamiento. | `agent.py` → `SYSTEM_PROMPT` |
| **Tools (function calling)** | Schema JSON que el modelo ve + función Python que tú ejecutas. | `tools/` |
| **Bucle del agente** | Repite mientras `stop_reason == "tool_use"`; tiene un límite de pasos. | `agent.py` → `preguntar()` |
| **Memoria corta** | El historial que se reenvía en cada llamada. | `agent.py`, `memoria.py` |
| **Memoria larga** | Notas en `data/notas.json` y conversación en `data/historial.json`. | `tools/notas.py`, `memoria.py` |
| **Control de contexto** | Los turnos antiguos se resumen para no crecer sin límite. | `agent.py` → `compactar()` |

### El protocolo de mensajes (lo más importante)
1. Envías: `system` + `tools` + `messages` (historial).
2. El modelo responde con bloques `text` y/o `tool_use` (`id`, `name`, `input`).
3. Tú ejecutas la tool y respondes con un mensaje `user` que contiene un bloque
   `tool_result` con el **mismo `tool_use_id`**.
4. Repites hasta que `stop_reason` sea `end_turn`.

`tests/test_agent.py` simula este intercambio con un modelo falso: léelo para verlo paso a paso.

### Control de contexto (v0.4)

El modelo no recuerda nada: en cada llamada reenvías todo el historial, y eso cuesta
tokens (y tiene un tope). La solución clásica es **resumir lo antiguo**:

1. Se cuenta en **turnos** (un turno = tu mensaje + todo lo que pasó hasta la respuesta final).
2. Al superar `MAX_TURNOS` (8), se resume todo salvo los últimos `CONSERVAR_TURNOS` (4).
3. El resumen se guarda aparte y se inyecta en el *system prompt*; los turnos recientes siguen completos.
4. Se corta **solo entre turnos**: la API exige que cada `tool_result` vaya justo después de su
   `tool_use`, y separarlos daría error.
5. Si el resumen falla (red, API), **no se borra nada**: se prefiere gastar más contexto que perder memoria.

Los dos límites están en `config.py`. En el chat puedes usar `/compactar` para forzarlo y
`/resumen` para ver qué "recuerda" el agente de la parte antigua.

## Instalación y uso

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt                      # instala el proyecto en modo editable
cp .env.example .env        # y pega tu clave de https://console.anthropic.com
pytest                      # pruebas sin API key
agente                      # conversar (equivale a: python -m agente)
```

Comandos dentro del chat: `/nuevo` (borra la memoria), `/resumen`, `/compactar`, `salir`.

Prueba con:
- `¿Cuánto es el 18% de IGV sobre 1250 soles más 35 de envío?` → usa la calculadora
- `¿Qué hora es en Madrid y en Lima?` → llama a la tool dos veces
- `Guarda una nota: comprar café` y luego, en otra sesión, `¿Qué notas tengo?` → te pide permiso y persiste
- Para ver el resumen sin esperar 9 turnos: conversa 5 turnos y escribe `/compactar`

En gris verás el razonamiento y cada llamada a herramienta (`🔧`).

## Ejercicios para seguir aprendiendo

1. **Nueva tool:** crea `tools/clima.py` con `TOOLS`, `FUNCIONES` y `REQUIERE_CONFIRMACION`,
   y añádelo a `MODULOS` en `tools/__init__.py`. No hay que tocar nada más.
2. **Compactar por tokens:** en vez de contar turnos, usa `usage.input_tokens` de la última respuesta.
3. **RAG:** una tool `buscar_documentos(consulta)` que busque en tus archivos `.txt`/PDF
   (empieza con búsqueda por palabras; luego prueba embeddings + una base vectorial como Chroma).
4. **Más guardrails:** agrega una herramienta de archivos y define qué requiere confirmación.
5. **Memoria semántica:** guarda hechos del usuario como notas y recupéralas por similitud.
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
