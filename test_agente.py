"""
Pruebas SIN API key: simulamos el modelo con un cliente falso.
Así se ve claramente el protocolo de mensajes que usa el bucle.

Ejecutar:  python -m pytest -q   (o simplemente: python test_agente.py)
"""

from types import SimpleNamespace as NS

from agent import Agente
from tools import calculadora, ejecutar_tool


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
    """Devuelve respuestas predefinidas, como si fuera Claude."""

    def __init__(self, respuestas):
        self.respuestas = iter(respuestas)
        self.messages = self
        self.llamadas = []

    def stream(self, **kwargs):
        self.llamadas.append(kwargs)
        return _Stream(next(self.respuestas))


def _pide_tool(nombre, args, id="t1"):
    return NS(stop_reason="tool_use", content=[
        NS(type="tool_use", id=id, name=nombre, input=args)])


def _final(texto):
    return NS(stop_reason="end_turn", content=[NS(type="text", text=texto)])


def test_calculadora():
    assert calculadora("(2 + 3) * 4") == "20"
    _, es_error = ejecutar_tool("calculadora", {"expresion": "__import__('os')"})
    assert es_error


def test_bucle_con_herramienta():
    cliente = ClienteFalso([
        _pide_tool("calculadora", {"expresion": "1200*0.18"}),
        _final("El IGV es 216."),
    ])
    agente = Agente(cliente=cliente, verbose=False)

    assert agente.preguntar("¿18% de 1200?") == "El IGV es 216."
    assert len(cliente.llamadas) == 2
    resultado = agente.historial[2]["content"][0]
    assert resultado["tool_use_id"] == "t1" and resultado["content"] == "216.0"


def test_streaming():
    trozos = []
    agente = Agente(cliente=ClienteFalso([_final("hola")]), verbose=False,
                    on_texto=trozos.append)
    agente.preguntar("hi")
    assert trozos == ["hola"]


def test_confirmacion_rechazada():
    cliente = ClienteFalso([
        _pide_tool("guardar_nota", {"texto": "x"}),
        _final("Ok, no la guardé."),
    ])
    agente = Agente(cliente=cliente, verbose=False, confirmar=lambda n, a: False)
    agente.preguntar("guarda x")
    resultado = agente.historial[2]["content"][0]
    assert resultado["is_error"] and "rechazó" in resultado["content"]


def test_persistencia(tmp_path=None):
    import json, tempfile, pathlib
    ruta = pathlib.Path(tempfile.mkdtemp()) / "h.json"
    a = Agente(cliente=ClienteFalso([
        _pide_tool("calculadora", {"expresion": "2+2"}), _final("4")]), verbose=False)
    a.preguntar("2+2?")
    a.guardar(ruta)
    json.loads(ruta.read_text(encoding="utf-8"))  # es JSON válido
    b = Agente(cliente=ClienteFalso([]), verbose=False)
    assert b.cargar(ruta) == len(a.historial) == 4
    assert b.historial[1]["content"][0]["name"] == "calculadora"


if __name__ == "__main__":
    test_calculadora()
    test_bucle_con_herramienta()
    test_streaming()
    test_confirmacion_rechazada()
    test_persistencia()
    print("✅ Todas las pruebas pasaron")
