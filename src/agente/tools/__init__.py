"""
Registro de herramientas.

Cada módulo de esta carpeta expone tres cosas:
  TOOLS                  -> schemas JSON que ve el modelo
  FUNCIONES              -> nombre -> función Python que ejecutamos nosotros
  REQUIERE_CONFIRMACION  -> nombres de tools que piden permiso humano

Para agregar una herramienta nueva: crea un módulo con esas tres cosas
y añádelo a MODULOS. No hay que tocar nada más.

El modelo nunca ejecuta código: solo dice "quiero llamar a X con estos
argumentos". Este programa la ejecuta y le devuelve el resultado.
"""

from . import calculadora, hora, notas

MODULOS = [calculadora, hora, notas]

TOOLS = [t for m in MODULOS for t in m.TOOLS]
FUNCIONES = {nombre: f for m in MODULOS for nombre, f in m.FUNCIONES.items()}
REQUIERE_CONFIRMACION = set().union(*(m.REQUIERE_CONFIRMACION for m in MODULOS))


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
