"""
Herramientas (tools) del agente.

Una herramienta tiene DOS partes:
  1. Un "schema" en JSON que se le envía al modelo: nombre, descripción y
     parámetros. El modelo solo ve esto; con eso decide CUÁNDO y CÓMO usarla.
  2. Una función Python que ejecutamos NOSOTROS cuando el modelo la pide.

El modelo nunca ejecuta código: solo dice "quiero llamar a X con estos
argumentos". Tu programa la ejecuta y le devuelve el resultado.
"""

import ast
import json
import operator
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

NOTAS_PATH = Path(__file__).parent / "notas.json"


# ---------------------------------------------------------------------------
# 1) Implementaciones
# ---------------------------------------------------------------------------

# Calculadora segura: evaluamos solo operaciones aritméticas (nada de eval()).
_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
    ast.USub: operator.neg, ast.FloorDiv: operator.floordiv,
}


def _eval(nodo):
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, (int, float)):
        return nodo.value
    if isinstance(nodo, ast.BinOp) and type(nodo.op) in _OPS:
        return _OPS[type(nodo.op)](_eval(nodo.left), _eval(nodo.right))
    if isinstance(nodo, ast.UnaryOp) and type(nodo.op) in _OPS:
        return _OPS[type(nodo.op)](_eval(nodo.operand))
    raise ValueError("Expresión no permitida")


def calculadora(expresion: str) -> str:
    return str(_eval(ast.parse(expresion, mode="eval").body))


def hora_actual(zona_horaria: str = "America/Lima") -> str:
    return datetime.now(ZoneInfo(zona_horaria)).strftime("%Y-%m-%d %H:%M:%S (%A)")


def _cargar_notas() -> list[str]:
    if NOTAS_PATH.exists():
        return json.loads(NOTAS_PATH.read_text(encoding="utf-8"))
    return []


def guardar_nota(texto: str) -> str:
    notas = _cargar_notas()
    notas.append(texto)
    NOTAS_PATH.write_text(json.dumps(notas, ensure_ascii=False, indent=2), encoding="utf-8")
    return f"Nota guardada. Total de notas: {len(notas)}"


def leer_notas() -> str:
    notas = _cargar_notas()
    if not notas:
        return "No hay notas guardadas."
    return "\n".join(f"{i + 1}. {n}" for i, n in enumerate(notas))


# ---------------------------------------------------------------------------
# 2) Schemas que ve el modelo (formato de la API de Claude)
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "name": "calculadora",
        "description": "Evalúa una expresión aritmética (+ - * / ** % //). "
                       "Úsala para cualquier cálculo en vez de calcular de memoria.",
        "input_schema": {
            "type": "object",
            "properties": {
                "expresion": {"type": "string", "description": "Ej: '(1200 * 0.18) + 50'"}
            },
            "required": ["expresion"],
        },
    },
    {
        "name": "hora_actual",
        "description": "Devuelve la fecha y hora actual en una zona horaria IANA.",
        "input_schema": {
            "type": "object",
            "properties": {
                "zona_horaria": {"type": "string", "description": "Ej: 'America/Lima', 'Europe/Madrid'"}
            },
        },
    },
    {
        "name": "guardar_nota",
        "description": "Guarda una nota de forma persistente (memoria a largo plazo del agente).",
        "input_schema": {
            "type": "object",
            "properties": {"texto": {"type": "string"}},
            "required": ["texto"],
        },
    },
    {
        "name": "leer_notas",
        "description": "Lee todas las notas guardadas anteriormente.",
        "input_schema": {"type": "object", "properties": {}},
    },
]

# Herramientas que modifican datos: piden confirmación humana (v0.2).
REQUIERE_CONFIRMACION = {"guardar_nota"}

# Mapa nombre -> función, para despachar las llamadas del modelo.
FUNCIONES = {
    "calculadora": calculadora,
    "hora_actual": hora_actual,
    "guardar_nota": guardar_nota,
    "leer_notas": leer_notas,
}


def ejecutar_tool(nombre: str, argumentos: dict) -> tuple[str, bool]:
    """Ejecuta una herramienta. Devuelve (resultado, es_error).

    Los errores NO rompen el agente: se le devuelven al modelo como texto
    para que pueda corregirse (p. ej. reintentar con otra expresión).
    """
    if nombre not in FUNCIONES:
        return f"Herramienta desconocida: {nombre}", True
    try:
        return FUNCIONES[nombre](**argumentos), False
    except Exception as e:
        return f"Error: {e}", True
