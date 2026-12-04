"""
El corazón del proyecto: el BUCLE DEL AGENTE.

Un "agente" es simplemente un LLM dentro de un bucle:

    while True:
        respuesta = modelo(historial, herramientas)
        si el modelo pidió herramientas:
            ejecutarlas y añadir los resultados al historial
            volver a preguntar al modelo
        si no:
            terminó -> devolver la respuesta final

Eso es todo. Frameworks como LangChain, LangGraph, CrewAI o el Claude Agent
SDK construyen sobre esta misma idea.
"""

import anthropic

from tools import TOOLS, ejecutar_tool

MODELO = "claude-sonnet-5-5"
MAX_PASOS = 10  # límite de seguridad para que el bucle no sea infinito

SYSTEM_PROMPT = """Eres un asistente útil que responde en español.
Tienes herramientas: úsalas cuando sirvan (cálculos, hora, notas) en lugar de adivinar.
Piensa paso a paso y sé breve en la respuesta final."""


class Agente:
    def __init__(self, cliente=None, verbose: bool = True):
        # El cliente lee ANTHROPIC_API_KEY del entorno.
        self.cliente = cliente or anthropic.Anthropic()
        self.verbose = verbose
        # Memoria de corto plazo: el historial completo de la conversación.
        # El modelo no recuerda nada entre llamadas; se lo reenviamos siempre.
        self.historial: list[dict] = []

    def _log(self, msg: str):
        if self.verbose:
            print(f"  \033[90m{msg}\033[0m")

    def preguntar(self, texto_usuario: str) -> str:
        self.historial.append({"role": "user", "content": texto_usuario})

        for paso in range(1, MAX_PASOS + 1):
            # 1) RAZONAR: el modelo ve historial + herramientas y decide qué hacer
            respuesta = self.cliente.messages.create(
                model=MODELO,
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=self.historial,
            )
            # Guardamos la respuesta tal cual (incluye los bloques tool_use)
            self.historial.append({"role": "assistant", "content": respuesta.content})

            # 2) ¿Terminó? stop_reason == "end_turn" -> respuesta final
            if respuesta.stop_reason != "tool_use":
                return "".join(b.text for b in respuesta.content if b.type == "text")

            # 3) ACTUAR: ejecutar cada herramienta que pidió el modelo
            resultados = []
            for bloque in respuesta.content:
                if bloque.type == "text" and bloque.text.strip():
                    self._log(f"💭 {bloque.text.strip()}")
                if bloque.type != "tool_use":
                    continue
                self._log(f"🔧 paso {paso}: {bloque.name}({bloque.input})")
                salida, es_error = ejecutar_tool(bloque.name, bloque.input)
                self._log(f"   ↳ {salida}")
                resultados.append({
                    "type": "tool_result",
                    "tool_use_id": bloque.id,  # enlaza el resultado con la petición
                    "content": salida,
                    "is_error": es_error,
                })

            # 4) OBSERVAR: devolvemos los resultados como mensaje del "user"
            self.historial.append({"role": "user", "content": resultados})

        return "⚠️ Se alcanzó el límite de pasos sin una respuesta final."
