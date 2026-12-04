"""
Pruebas SIN API key: simulamos el modelo con un cliente falso.
Así se ve claramente el protocolo de mensajes que usa el bucle.

Ejecutar:  python -m pytest -q   (o simplemente: python test_agente.py)
"""

from types import SimpleNamespace as NS

from agent import Agente
from tools import calculadora, ejecutar_tool


class ClienteFalso:
    """Devuelve respuestas predefinidas, como si fuera Claude."""

    def __init__(self, respuestas):
        self.respuestas = iter(respuestas)
        self.messages = self
        self.llamadas = []

    def create(self, **kwargs):
        self.llamadas.append(kwargs)
        return next(self.respuestas)


def test_calculadora():
    assert calculadora("(2 + 3) * 4") == "20"
    salida, es_error = ejecutar_tool("calculadora", {"expresion": "__import__('os')"})
    assert es_error


def test_bucle_con_herramienta():
    cliente = ClienteFalso([
        # Paso 1: el "modelo" pide usar la calculadora
        NS(stop_reason="tool_use", content=[
            NS(type="tool_use", id="t1", name="calculadora", input={"expresion": "1200*0.18"}),
        ]),
        # Paso 2: con el resultado, da la respuesta final
        NS(stop_reason="end_turn", content=[NS(type="text", text="El IGV es 216.")]),
    ])
    agente = Agente(cliente=cliente, verbose=False)

    assert agente.preguntar("¿18% de 1200?") == "El IGV es 216."
    assert len(cliente.llamadas) == 2
    # El resultado de la herramienta volvió al modelo enlazado por id:
    resultado = agente.historial[2]["content"][0]
    assert resultado["tool_use_id"] == "t1" and resultado["content"] == "216.0"


if __name__ == "__main__":
    test_calculadora()
    test_bucle_con_herramienta()
    print("✅ Todas las pruebas pasaron")
