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

v0.2: streaming y confirmación humana para herramientas sensibles.
v0.3: el historial se guarda y se recupera entre sesiones.
v0.4: control de contexto: los turnos antiguos se resumen para que el
      historial (y el costo) no crezca sin límite.
"""

import anthropic

from . import config, memoria
from .tools import REQUIERE_CONFIRMACION, TOOLS, ejecutar_tool

SYSTEM_PROMPT = """Eres un asistente útil que responde en español.
Tienes herramientas: úsalas cuando sirvan (cálculos, hora, notas) en lugar de adivinar.
Piensa paso a paso y sé breve en la respuesta final."""

PROMPT_RESUMEN = """Eres el módulo de memoria de un asistente. Condensa la conversación en un
resumen en español, de máximo 150 palabras, en viñetas cortas. Incluye solo lo que
pueda hacer falta después: datos y preferencias del usuario, hechos, cifras y
decisiones, y tareas pendientes. No inventes nada ni agregues comentarios.
Si hay un RESUMEN PREVIO, intégralo con lo nuevo en un único resumen."""


class Agente:
    def __init__(self, cliente=None, verbose: bool = True, on_texto=None, confirmar=None,
                 max_turnos: int = config.MAX_TURNOS,
                 conservar_turnos: int = config.CONSERVAR_TURNOS):
        """
        on_texto(str):   se llama con cada trozo de texto según se genera (streaming).
        confirmar(nombre, args) -> bool: se llama antes de ejecutar una herramienta
                         sensible. Si es None, se ejecutan sin preguntar.
        max_turnos:      al superar este número de turnos se compacta el historial.
        conservar_turnos: cuántos turnos recientes se mantienen completos al compactar.
        """
        self.cliente = cliente or anthropic.Anthropic()
        self.verbose = verbose
        self.on_texto = on_texto
        self.confirmar = confirmar
        self.max_turnos = max_turnos
        self.conservar_turnos = max(1, conservar_turnos)
        # Memoria de corto plazo: los mensajes recientes + un resumen de lo antiguo.
        self.historial: list[dict] = []
        self.resumen: str = ""

    # --- Persistencia (v0.3) -------------------------------------------------
    def guardar(self, ruta) -> None:
        memoria.guardar_estado(ruta, self.historial, self.resumen)

    def cargar(self, ruta) -> int:
        """Carga el estado guardado. Devuelve cuántos mensajes recuperó."""
        self.historial, self.resumen = memoria.cargar_estado(ruta)
        return len(self.historial)

    def reiniciar(self) -> None:
        self.historial, self.resumen = [], ""

    # --- Control de contexto (v0.4) -------------------------------------------
    def _system(self) -> str:
        if not self.resumen:
            return SYSTEM_PROMPT
        return (f"{SYSTEM_PROMPT}\n\nResumen de la conversación anterior "
                f"(esos mensajes ya no están en el historial):\n{self.resumen}")

    def _resumir(self, mensajes: list[dict]) -> str:
        partes = []
        if self.resumen:
            partes.append(f"RESUMEN PREVIO:\n{self.resumen}")
        partes.append("CONVERSACIÓN A INCORPORAR:\n" + memoria.a_transcripcion(mensajes))
        r = self.cliente.messages.create(
            model=config.MODELO,
            max_tokens=700,
            system=PROMPT_RESUMEN,
            messages=[{"role": "user", "content": "\n\n".join(partes)}],
        )
        texto = "".join(b.text for b in r.content if b.type == "text").strip()
        if not texto:
            raise ValueError("el modelo devolvió un resumen vacío")
        return texto

    def compactar(self, forzar: bool = False) -> bool:
        """Resume los turnos antiguos y deja solo los últimos `conservar_turnos`.

        Devuelve True si compactó. Corta siempre en el inicio de un turno, para no
        separar un tool_use de su tool_result. Si el resumen falla, el historial
        queda intacto (mejor gastar más contexto que perder memoria).
        """
        inicios = memoria.inicios_de_turno(self.historial)
        if not forzar and len(inicios) <= self.max_turnos:
            return False
        if len(inicios) <= self.conservar_turnos:
            return False  # no hay turnos antiguos que resumir
        corte = inicios[-self.conservar_turnos]
        try:
            nuevo = self._resumir(self.historial[:corte])
        except Exception as e:
            self._log(f"⚠️ No se pudo resumir ({e}); se conserva el historial completo.")
            return False
        self.resumen = nuevo
        self.historial = self.historial[corte:]
        return True

    # --- Bucle del agente ---------------------------------------------------------
    def _log(self, msg: str):
        if self.verbose:
            print(f"\n  \033[90m{msg}\033[0m")

    def _llamar_modelo(self):
        """Una llamada al modelo con streaming. Devuelve el mensaje completo."""
        with self.cliente.messages.stream(
            model=config.MODELO,
            max_tokens=1024,
            system=self._system(),
            tools=TOOLS,
            messages=self.historial,
        ) as stream:
            for trozo in stream.text_stream:
                if self.on_texto:
                    self.on_texto(trozo)
            return stream.get_final_message()

    def preguntar(self, texto_usuario: str) -> str:
        # Antes de añadir el turno nuevo, compactamos si el historial creció de más.
        if self.compactar():
            self._log(f"🗜️ Contexto compactado: quedan {len(self.historial)} mensajes + resumen.")

        self.historial.append({"role": "user", "content": texto_usuario})

        for paso in range(1, config.MAX_PASOS + 1):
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
