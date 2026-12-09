"""Interfaz de terminal (REPL) para conversar con el agente."""

import os
import sys

from dotenv import load_dotenv

from . import __version__, config
from .agent import Agente

AYUDA = "Comandos: /nuevo (borra la memoria), /resumen (ver el resumen), /compactar, salir"


def confirmar(nombre: str, args: dict) -> bool:
    r = input(f"\n  ⚠️  El agente quiere ejecutar {nombre}({args}). ¿Permitir? [s/N] ")
    return r.strip().lower() in {"s", "si", "sí", "y", "yes"}


def main():
    load_dotenv(config.RAIZ / ".env")  # carga ANTHROPIC_API_KEY
    load_dotenv()                      # y también desde el directorio actual
    if not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("Falta ANTHROPIC_API_KEY. Copia .env.example a .env y pon tu clave.")

    historial = config.DATA_DIR / "historial.json"
    agente = Agente(
        on_texto=lambda t: print(t, end="", flush=True),  # streaming
        confirmar=confirmar,                              # human-in-the-loop
    )
    previos = agente.cargar(historial)
    print(f"🤖 Mini-agente v{__version__} listo. {AYUDA}")
    if previos or agente.resumen:
        extra = " + resumen" if agente.resumen else ""
        print(f"   (conversación anterior recuperada: {previos} mensajes{extra})")
    print()

    while True:
        try:
            texto = input("tú > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if texto.lower() in {"salir", "exit", "quit"}:
            break
        if texto == "/nuevo":
            agente.reiniciar()
            historial.unlink(missing_ok=True)
            print("🧹 Conversación reiniciada.\n")
        elif texto == "/resumen":
            print(f"📝 {agente.resumen or '(todavía no hay resumen)'}\n")
        elif texto == "/compactar":
            if agente.compactar(forzar=True):
                agente.guardar(historial)
                print(f"🗜️ Compactado. Resumen:\n{agente.resumen}\n")
            else:
                print(f"Nada que compactar: se conservan los últimos "
                      f"{agente.conservar_turnos} turnos completos y aún no hay más antiguos.\n")
        elif texto:
            print("\n🤖 ", end="")
            agente.preguntar(texto)
            agente.guardar(historial)  # persiste tras cada turno
            print("\n")


if __name__ == "__main__":
    main()
