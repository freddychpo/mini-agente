"""Notas persistentes: la memoria a largo plazo del agente."""

import json

from .. import config


def _ruta():
    # Se calcula al llamar (no al importar) para poder redirigir DATA_DIR en tests.
    return config.DATA_DIR / "notas.json"


def _cargar() -> list[str]:
    ruta = _ruta()
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []


def guardar_nota(texto: str) -> str:
    notas = _cargar()
    notas.append(texto)
    ruta = _ruta()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(notas, ensure_ascii=False, indent=2), encoding="utf-8")
    return f"Nota guardada. Total de notas: {len(notas)}"


def leer_notas() -> str:
    notas = _cargar()
    if not notas:
        return "No hay notas guardadas."
    return "\n".join(f"{i + 1}. {n}" for i, n in enumerate(notas))


TOOLS = [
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
FUNCIONES = {"guardar_nota": guardar_nota, "leer_notas": leer_notas}
# Herramientas que modifican datos: piden confirmación humana (v0.2)
REQUIERE_CONFIRMACION = {"guardar_nota"}
