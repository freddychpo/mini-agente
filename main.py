"""Interfaz de terminal (REPL) para conversar con el agente."""

import os
import sys

from pathlib import Path

from dotenv import load_dotenv

from agent import Agente, __version__

load_dotenv()  # carga ANTHROPIC_API_KEY desde el archivo .env
HISTORIAL = Path(__file__).parent / "historial.json"


def confirmar(nombre: str, args: dict) -> bool:
    r = input(f"\n  ⚠️  El agente quiere ejecutar {nombre}({args}). ¿Permitir? [s/N] ")
    return r.strip().lower() in {"s", "si", "sí", "y", "yes"}


def main():
    if not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("Falta ANTHROPIC_API_KEY. Copia .env.example a .env y pon tu clave.")

    agente = Agente(
        on_texto=lambda t: print(t, end="", flush=True),  # streaming
        confirmar=confirmar,                              # human-in-the-loop
    )
    previos = agente.cargar(HISTORIAL)
    print(f"🤖 Mini-agente v{__version__} listo. 'salir' termina, '/nuevo' borra la memoria.")
    if previos:
        print(f"   (conversación anterior recuperada: {previos} mensajes)")
    print()
    while True:
        try:
            texto = input("tú > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if texto.lower() in {"salir", "exit", "quit"}:
            break
        if texto == "/nuevo":
            agente.historial = []
            HISTORIAL.unlink(missing_ok=True)
            print("🧹 Conversación reiniciada.\n")
        elif texto:
            print("\n🤖 ", end="")
            agente.preguntar(texto)
            agente.guardar(HISTORIAL)  # persiste tras cada turno
            print("\n")


if __name__ == "__main__":
    main()
