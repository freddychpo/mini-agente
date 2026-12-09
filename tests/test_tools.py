from agente.tools import FUNCIONES, REQUIERE_CONFIRMACION, TOOLS, ejecutar_tool
from agente.tools.calculadora import calculadora


def test_calculadora():
    assert calculadora("(2 + 3) * 4") == "20"


def test_calculadora_rechaza_codigo():
    _, es_error = ejecutar_tool("calculadora", {"expresion": "__import__('os')"})
    assert es_error


def test_herramienta_desconocida():
    salida, es_error = ejecutar_tool("no_existe", {})
    assert es_error and "desconocida" in salida


def test_registro_consistente():
    # Cada schema tiene su función, y las que piden confirmación existen
    nombres = {t["name"] for t in TOOLS}
    assert nombres == set(FUNCIONES)
    assert REQUIERE_CONFIRMACION <= nombres


def test_notas_persisten(datos_temporales):
    assert ejecutar_tool("leer_notas", {})[0] == "No hay notas guardadas."
    ejecutar_tool("guardar_nota", {"texto": "comprar café"})
    assert "1. comprar café" in ejecutar_tool("leer_notas", {})[0]
    assert (datos_temporales / "notas.json").exists()
