"""Interfaz de terminal (REPL) para conversar con el agente."""

import os
import sys

from dotenv import load_dotenv

from agent import Agente

load_dotenv()  # carga ANTHROPIC_API_KEY desde el archivo .env


def main():
    if not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("Falta ANTHROPIC_API_KEY. Copia .env.example a .env y pon tu clave.")

    agente = Agente()
    print("🤖 Mini-agente listo. Escribe 'salir' para terminar.\n")
    while True:
        try:
            texto = input("tú > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if texto.lower() in {"salir", "exit", "quit"}:
            break
        if texto:
            print(f"\n🤖 {agente.preguntar(texto)}\n")


if __name__ == "__main__":
    main()
