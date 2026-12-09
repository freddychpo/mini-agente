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

v0.2: la respuesta se muestra en streaming y las herramientas sensibles
piden confirmación humana (human-in-the-loop).
"""

import json
from pathlib import Path

import anthropic

from tools import REQUIERE_CONFIRMACION, TOOLS, ejecutar_tool

__version__ = "0.3.0"

MODELO = "claude-sonnet-5-5"
MAX_PASOS = 10  # límite de seguridad para que el bucle no sea infinito

SYSTEM_PROMPT = """Eres un asistente útil que responde en español.
Tienes herramientas: úsalas cuando sirvan (cálculos, hora, notas) en lugar de adivinar.
Piensa paso a paso y sé breve en la respuesta final."""


class Agente:
    def __init__(self, cliente=None, verbose: bool = True, on_texto=None, confirmar=None):
        """
        on_texto(str):   se llama con cada trozo de texto según se genera (streaming).
        confirmar(nombre, args) -> bool: se llama antes de ejecutar una herramienta
                         sensible. Si es None, se ejecutan sin preguntar.
        """
        self.cliente = cliente or anthropic.Anthropic()
        self.verbose = verbose
        self.on_texto = on_texto
        self.confirmar = confirmar
        # Memoria de corto plazo: el historial completo de la conversación.
        self.historial: list[dict] = []

    # --- Persistencia (v0.3) -------------------------------------------------
    @staticmethod
    def _a_dict(contenido):
        """Convierte los bloques del SDK (objetos) a dicts JSON-serializables."""
        if isinstance(contenido, str):
            return contenido
        # Solo los campos que la API acepta al reenviar el historial
        # (evita que campos extra del SDK provoquen un error 400 al recargar).
        permitidos = {
            "text": ("type", "text"),
            "tool_use": ("type", "id", "name", "input"),
            "tool_result": ("type", "tool_use_id", "content", "is_error"),
        }
        salida = []
        for b in contenido:
            if isinstance(b, dict):
                d = b
            elif hasattr(b, "model_dump"):
                d = b.model_dump(exclude_none=True)
            else:
                d = {k: v for k, v in vars(b).items() if v is not None}
            campos = permitidos.get(d.get("type"))
            salida.append({k: d[k] for k in campos if k in d} if campos else d)
        return salida

    def guardar(self, ruta):
        datos = [{"role": m["role"], "content": self._a_dict(m["content"])}
                 for m in self.historial]
        Path(ruta).write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")

    def cargar(self, ruta) -> int:
        """Carga un historial guardado. Devuelve cuántos mensajes recuperó."""
        ruta = Path(ruta)
        if ruta.exists():
            self.historial = json.loads(ruta.read_text(encoding="utf-8"))
        return len(self.historial)

    def _log(self, msg: str):
        if self.verbose:
            print(f"\n  \033[90m{msg}\033[0m")

    def _llamar_modelo(self):
        """Una llamada al modelo con streaming. Devuelve el mensaje completo."""
        with self.cliente.messages.stream(
            model=MODELO,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=self.historial,
        ) as stream:
            for trozo in stream.text_stream:
                if self.on_texto:
                    self.on_texto(trozo)
            return stream.get_final_message()

    def preguntar(self, texto_usuario: str) -> str:
        self.historial.append({"role": "user", "content": texto_usuario})

        for paso in range(1, MAX_PASOS + 1):
            # 1) RAZONAR
            respuesta = self._llamar_modelo()
            self.historial.append({"role": "assistant", "content": respuesta.content})

            # 2) ¿Terminó?
            if respuesta.stop_reason != "tool_use":
                return "".join(b.text for b in respuesta.content if b.type == "text")

            # 3) ACTUAR
            resultados = []
            for bloque in respuesta.content:
                if bloque.type != "tool_use":
                    continue
                self._log(f"🔧 paso {paso}: {bloque.name}({bloque.input})")

                if (bloque.name in REQUIERE_CONFIRMACION and self.confirmar
                        and not self.confirmar(bloque.name, bloque.input)):
                    salida, es_error = "El usuario rechazó ejecutar esta herramienta.", True
                else:
                    salida, es_error = ejecutar_tool(bloque.name, bloque.input)

                self._log(f"   ↳ {salida}")
                resultados.append({
                    "type": "tool_result",
                    "tool_use_id": bloque.id,
                    "content": salida,
                    "is_error": es_error,
                })

            # 4) OBSERVAR
            self.historial.append({"role": "user", "content": resultados})

        return "⚠️ Se alcanzó el límite de pasos sin una respuesta final."
