"""Configuration OBSpilot — charge les paramètres depuis .env avec fallback."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Charger .env depuis la racine du projet
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_path)

OBS_HOST: str = os.getenv("OBS_HOST", "localhost")
OBS_PORT: int = int(os.getenv("OBS_PORT", "4455"))
OBS_PASSWORD: str = os.getenv("OBS_PASSWORD", "")
