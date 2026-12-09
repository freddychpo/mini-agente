"""
Memoria de la conversación: serialización, persistencia y utilidades para
compactar el historial (v0.4).

Conceptos:
  - Un TURNO empieza con un mensaje del usuario en texto plano y llega hasta
    justo antes del siguiente. Dentro hay pares assistant(tool_use) /
    user(tool_result) que NO se pueden separar: la API exige que cada
    tool_result tenga su tool_use justo antes. Por eso se compacta siempre
    en el límite entre turnos.
  - El RESUMEN es texto que reemplaza a los turnos antiguos. Se guarda aparte
    del historial y se inyecta en el system prompt.
"""

import json
from pathlib import Path

FORMATO = 2  # v0.3 guardaba solo una lista de mensajes; v0.4 guarda {resumen, mensajes}

# Solo los campos que la API acepta al reenviar el historial
# (evita que campos extra del SDK provoquen un error 400 al recargar).
_PERMITIDOS = {
    "text": ("type", "text"),
    "tool_use": ("type", "id", "name", "input"),
    "tool_result": ("type", "tool_use_id", "content", "is_error"),
}


def a_dict(contenido):
    """Convierte los bloques del SDK (objetos) a dicts JSON-serializables."""
    if isinstance(contenido, str):
        return contenido
    salida = []
    for b in contenido:
        if isinstance(b, dict):
            d = b
        elif hasattr(b, "model_dump"):
            d = b.model_dump(exclude_none=True)
        else:
            d = {k: v for k, v in vars(b).items() if v is not None}
        campos = _PERMITIDOS.get(d.get("type"))
        salida.append({k: d[k] for k in campos if k in d} if campos else d)
    return salida


def inicios_de_turno(historial: list[dict]) -> list[int]:
    """Índices donde empieza cada turno (mensaje de usuario en texto plano)."""
    return [i for i, m in enumerate(historial)
            if m["role"] == "user" and isinstance(m["content"], str)]


def a_transcripcion(mensajes: list[dict], max_resultado: int = 300) -> str:
    """Convierte mensajes a texto legible para que el modelo los resuma.

    Las llamadas a herramientas se escriben como texto: así la petición de
    resumen no necesita declarar `tools` ni respetar el emparejamiento.
    """
    lineas = []
    for m in mensajes:
        quien = "Asistente" if m["role"] == "assistant" else "Usuario"
        contenido = m["content"]
        if isinstance(contenido, str):
            lineas.append(f"{quien}: {contenido}")
            continue
        for b in a_dict(contenido):
            tipo = b.get("type")
            if tipo == "text":
                lineas.append(f"{quien}: {b['text']}")
            elif tipo == "tool_use":
                lineas.append(f"[Herramienta {b['name']} "
                              f"{json.dumps(b['input'], ensure_ascii=False)}]")
            elif tipo == "tool_result":
                lineas.append(f"[Resultado: {str(b['content'])[:max_resultado]}]")
    return "\n".join(lineas)


def guardar_estado(ruta, historial: list[dict], resumen: str = "") -> None:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    datos = {
        "formato": FORMATO,
        "resumen": resumen,
        "mensajes": [{"role": m["role"], "content": a_dict(m["content"])} for m in historial],
    }
    # Escritura atómica: si el proceso se corta, no queda un JSON a medias.
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(ruta)


def cargar_estado(ruta) -> tuple[list[dict], str]:
    """Devuelve (historial, resumen). Acepta el formato de la v0.3 (lista)."""
    ruta = Path(ruta)
    if not ruta.exists():
        return [], ""
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        # Archivo corrupto: lo apartamos en vez de romper el arranque.
        ruta.replace(ruta.with_suffix(ruta.suffix + ".corrupto"))
        return [], ""
    if isinstance(datos, list):  # formato 0.3
        return datos, ""
    return datos.get("mensajes", []), datos.get("resumen", "")
