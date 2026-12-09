"""Hora actual en cualquier zona horaria."""

from datetime import datetime
from zoneinfo import ZoneInfo


def hora_actual(zona_horaria: str = "America/Lima") -> str:
    return datetime.now(ZoneInfo(zona_horaria)).strftime("%Y-%m-%d %H:%M:%S (%A)")


TOOLS = [{
    "name": "hora_actual",
    "description": "Devuelve la fecha y hora actual en una zona horaria IANA.",
    "input_schema": {
        "type": "object",
        "properties": {
            "zona_horaria": {"type": "string", "description": "Ej: 'America/Lima', 'Europe/Madrid'"}
        },
    },
}]
FUNCIONES = {"hora_actual": hora_actual}
REQUIERE_CONFIRMACION: set[str] = set()
