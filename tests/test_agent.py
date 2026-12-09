from agente.agent import Agente
from fakes import ClienteFalso, final, pide_tool


def test_bucle_con_herramienta():
    cliente = ClienteFalso([
        pide_tool("calculadora", {"expresion": "1200*0.18"}),
        final("El IGV es 216."),
    ])
    agente = Agente(cliente=cliente, verbose=False)

    assert agente.preguntar("¿18% de 1200?") == "El IGV es 216."
    assert len(cliente.llamadas) == 2
    # El resultado de la herramienta vuelve al modelo enlazado por id
    resultado = agente.historial[2]["content"][0]
    assert resultado["tool_use_id"] == "t1" and resultado["content"] == "216.0"


def test_streaming():
    trozos = []
    agente = Agente(cliente=ClienteFalso([final("hola")]), verbose=False,
                    on_texto=trozos.append)
    agente.preguntar("hi")
    assert trozos == ["hola"]


def test_confirmacion_rechazada():
    cliente = ClienteFalso([
        pide_tool("guardar_nota", {"texto": "x"}),
        final("Ok, no la guardé."),
    ])
    agente = Agente(cliente=cliente, verbose=False, confirmar=lambda n, a: False)
    agente.preguntar("guarda x")
    resultado = agente.historial[2]["content"][0]
    assert resultado["is_error"] and "rechazó" in resultado["content"]


def test_confirmacion_aceptada_ejecuta(datos_temporales):
    cliente = ClienteFalso([pide_tool("guardar_nota", {"texto": "x"}), final("Listo.")])
    agente = Agente(cliente=cliente, verbose=False, confirmar=lambda n, a: True)
    agente.preguntar("guarda x")
    assert (datos_temporales / "notas.json").exists()
