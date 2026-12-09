"""
Un "Claude falso" para probar el bucle SIN API key.

Devuelve respuestas predefinidas, en el mismo orden en que se hagan las
llamadas (tanto `stream` como `create`). Así se ve el protocolo de mensajes.
"""

from types import SimpleNamespace as NS


class _Stream:
    """Imita el objeto que devuelve client.messages.stream(...)."""

    def __init__(self, mensaje):
        self.mensaje = mensaje

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    @property
    def text_stream(self):
        return (b.text for b in self.mensaje.content if b.type == "text")

    def get_final_message(self):
        return self.mensaje


class ClienteFalso:
    def __init__(self, respuestas=()):
        self.respuestas = iter(respuestas)
        self.messages = self
        self.llamadas = []  # kwargs de cada llamada, para inspeccionar en los tests

    def stream(self, **kwargs):
        self.llamadas.append(kwargs)
        return _Stream(next(self.respuestas))

    def create(self, **kwargs):
        self.llamadas.append(kwargs)
        return next(self.respuestas)


def pide_tool(nombre, args, id="t1"):
    return NS(stop_reason="tool_use", content=[
        NS(type="tool_use", id=id, name=nombre, input=args)])


def final(texto):
    return NS(stop_reason="end_turn", content=[NS(type="text", text=texto)])
