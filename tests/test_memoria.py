import json

from agente import memoria
from agente.agent import Agente
from fakes import ClienteFalso, final, pide_tool


def _conversar(agente, n):
    """Simula n turnos simples (cada uno: 1 pregunta, 1 respuesta)."""
    for i in range(n):
        agente.preguntar(f"pregunta {i}")


# --- Persistencia (v0.3) ---------------------------------------------------------

def test_persistencia(tmp_path):
    ruta = tmp_path / "h.json"
    a = Agente(cliente=ClienteFalso([pide_tool("calculadora", {"expresion": "2+2"}),
                                     final("4")]), verbose=False)
    a.preguntar("2+2?")
    a.guardar(ruta)
    json.loads(ruta.read_text(encoding="utf-8"))  # es JSON válido

    b = Agente(cliente=ClienteFalso(), verbose=False)
    assert b.cargar(ruta) == len(a.historial) == 4
    assert b.historial[1]["content"][0]["name"] == "calculadora"


def test_carga_formato_v03(tmp_path):
    """Un historial.json de la v0.3 (lista pelada) sigue funcionando."""
    ruta = tmp_path / "h.json"
    ruta.write_text(json.dumps([{"role": "user", "content": "hola"}]), encoding="utf-8")
    a = Agente(cliente=ClienteFalso(), verbose=False)
    assert a.cargar(ruta) == 1 and a.resumen == ""


def test_archivo_corrupto_no_rompe(tmp_path):
    ruta = tmp_path / "h.json"
    ruta.write_text("{ esto no es json", encoding="utf-8")
    a = Agente(cliente=ClienteFalso(), verbose=False)
    assert a.cargar(ruta) == 0
    assert (tmp_path / "h.json.corrupto").exists()


# --- Control de contexto (v0.4) ----------------------------------------------------

def test_no_compacta_bajo_el_umbral():
    cliente = ClienteFalso([final("r")] * 3)
    a = Agente(cliente=cliente, verbose=False, max_turnos=5, conservar_turnos=2)
    _conversar(a, 3)
    assert a.resumen == "" and len(a.historial) == 6


def test_compacta_y_conserva_turnos_recientes():
    # 5 turnos normales; al preguntar el 6º ya hay 5 > max_turnos=4 -> llamada extra de resumen
    respuestas = [final(f"r{i}") for i in range(5)] + [final("RESUMEN"), final("r5")]
    cliente = ClienteFalso(respuestas)
    a = Agente(cliente=cliente, verbose=False, max_turnos=4, conservar_turnos=2)
    _conversar(a, 6)

    assert a.resumen == "RESUMEN"
    # Quedan los 2 últimos turnos completos antes del nuevo + el nuevo = 3 turnos
    assert [m["content"] for m in a.historial if isinstance(m["content"], str)] == \
        ["pregunta 3", "pregunta 4", "pregunta 5"]
    # La petición de resumen (create) llevó el texto antiguo y NO declaró tools
    peticion = cliente.llamadas[5]
    assert "pregunta 0" in peticion["messages"][0]["content"]
    assert "tools" not in peticion


def test_el_resumen_viaja_en_el_system_prompt():
    cliente = ClienteFalso([final("r")])
    a = Agente(cliente=cliente, verbose=False)
    a.resumen = "- Se llama Ana"
    a.preguntar("hola")
    assert "Se llama Ana" in cliente.llamadas[0]["system"]


def test_compactar_no_separa_tool_use_de_tool_result():
    respuestas = [pide_tool("calculadora", {"expresion": "1+1"}, id="a"), final("2"),
                  pide_tool("calculadora", {"expresion": "2+2"}, id="b"), final("4"),
                  final("RESUMEN"), final("ok")]
    a = Agente(cliente=ClienteFalso(respuestas), verbose=False, max_turnos=1, conservar_turnos=1)
    for q in ("uno", "dos", "tres"):
        a.preguntar(q)

    assert a.resumen == "RESUMEN"  # sí hubo compactación (con herramientas de por medio)
    # El historial recortado debe empezar en un turno completo (texto de usuario)
    assert a.historial[0]["content"] == "dos"
    # y no debe haber tool_result sin su tool_use justo antes
    for i, m in enumerate(a.historial):
        if isinstance(m["content"], list) and m["role"] == "user":
            ids_prev = {b.id for b in a.historial[i - 1]["content"] if b.type == "tool_use"}
            assert {b["tool_use_id"] for b in m["content"]} <= ids_prev


def test_resumen_previo_se_integra():
    cliente = ClienteFalso([final("r")] * 3 + [final("NUEVO RESUMEN")])
    a = Agente(cliente=cliente, verbose=False, max_turnos=10, conservar_turnos=1)
    a.resumen = "- dato viejo"
    _conversar(a, 3)
    assert a.compactar(forzar=True) is True
    peticion = cliente.llamadas[-1]["messages"][0]["content"]
    assert "RESUMEN PREVIO" in peticion and "dato viejo" in peticion
    assert a.resumen == "NUEVO RESUMEN"


def test_si_falla_el_resumen_no_se_pierde_historial():
    class Roto(ClienteFalso):
        def create(self, **kw):
            raise RuntimeError("sin red")

    a = Agente(cliente=Roto([final("r")] * 4), verbose=False, max_turnos=2, conservar_turnos=1)
    _conversar(a, 3)
    antes = list(a.historial)
    assert a.compactar() is False
    assert a.historial == antes and a.resumen == ""


def test_resumen_se_persiste_y_se_recarga(tmp_path):
    ruta = tmp_path / "h.json"
    a = Agente(cliente=ClienteFalso([final("r")]), verbose=False)
    a.resumen = "- dato"
    a.preguntar("hola")
    a.guardar(ruta)
    b = Agente(cliente=ClienteFalso(), verbose=False)
    b.cargar(ruta)
    assert b.resumen == "- dato"


def test_inicios_de_turno():
    h = [{"role": "user", "content": "a"},
         {"role": "assistant", "content": []},
         {"role": "user", "content": [{"type": "tool_result"}]},
         {"role": "user", "content": "b"}]
    assert memoria.inicios_de_turno(h) == [0, 3]
