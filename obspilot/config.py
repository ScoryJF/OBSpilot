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

# Scène OBS dédiée à la composition finale
OBS_SCENE: str = os.getenv("OBS_SCENE", "OBSpilot")
# Sources dans la scène dédiée (items de scène OBS indépendants)
OBS_MAIN_SOURCE: str = os.getenv("OBS_MAIN_SOURCE", "OBSpilot - Présentation")
OBS_CAMERA_SOURCE: str = os.getenv("OBS_CAMERA_SOURCE", "")
OBS_TOP_RIGHT_SOURCE: str = os.getenv("OBS_TOP_RIGHT_SOURCE", "")
