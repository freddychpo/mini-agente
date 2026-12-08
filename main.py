"""Interfaz de terminal (REPL) para conversar con el agente."""

import os
import sys

from dotenv import load_dotenv

from agent import Agente, __version__

load_dotenv()  # carga ANTHROPIC_API_KEY desde el archivo .env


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
    print(f"🤖 Mini-agente v{__version__} listo. Escribe 'salir' para terminar.\n")
    while True:
        try:
            texto = input("tú > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if texto.lower() in {"salir", "exit", "quit"}:
            break
        if texto:
            print("\n🤖 ", end="")
            agente.preguntar(texto)
            print("\n")


if __name__ == "__main__":
    main()
