"""Calculadora segura: evalúa solo aritmética (nada de eval())."""

import ast
import operator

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


# Lo que ve el modelo (schema) + la función que ejecutamos nosotros
TOOLS = [{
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
}]
FUNCIONES = {"calculadora": calculadora}
REQUIERE_CONFIRMACION: set[str] = set()
