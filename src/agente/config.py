"""Configuración central: rutas y parámetros del agente."""

import os
from pathlib import Path

# Raíz del proyecto (donde viven .env y data/)
RAIZ = Path(__file__).resolve().parents[2]

# Carpeta de datos (historial.json, notas.json). Se puede cambiar con AGENTE_DATA.
# Se lee en tiempo de ejecución (config.DATA_DIR), así los tests pueden redirigirla.
DATA_DIR = Path(os.getenv("AGENTE_DATA", RAIZ / "data"))

MODELO = "claude-sonnet-5-5"
MAX_PASOS = 10  # límite de seguridad para que el bucle no sea infinito

# Control de contexto (v0.4)
MAX_TURNOS = 8          # al pasar de este número de turnos se compacta el historial
CONSERVAR_TURNOS = 4    # los últimos N turnos se mantienen completos
