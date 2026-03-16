"""Configuration persistante OBSpilot — stockage JSON dans ~/.obspilot/.

Gère la configuration des scènes et sources OBS indépendamment de .env.
Migration automatique depuis .env si le fichier JSON n'existe pas encore.
"""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from pathlib import Path

logger = logging.getLogger("obspilot.setup_config")

_CONFIG_DIR_NAME = ".obspilot"
_CONFIG_FILE_NAME = "config.json"


@dataclass
class SetupConfig:
    """Configuration de la scène et des sources OBS."""

    scene_name: str = "OBSpilot"
    main_source: str = ""
    camera_source: str = ""
    top_right_source: str = ""


def get_config_path() -> Path:
    """Retourne le chemin vers ~/.obspilot/config.json."""
    return Path.home() / _CONFIG_DIR_NAME / _CONFIG_FILE_NAME


def load_config(config_path: Path | None = None) -> SetupConfig:
    """Charge la configuration depuis le fichier JSON.

    Si le fichier n'existe pas, migre les valeurs depuis .env puis retourne
    les defaults. Ne lève jamais d'exception.
    """
    path = config_path or get_config_path()

    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                logger.warning("config.json invalide (pas un objet), utilisation des défauts")
                return _migrate_from_env()
            return SetupConfig(
                scene_name=data.get("scene_name", "OBSpilot"),
                main_source=data.get("main_source", ""),
                camera_source=data.get("camera_source", ""),
                top_right_source=data.get("top_right_source", ""),
            )
        except (json.JSONDecodeError, OSError) as e:
            logger.warning("Impossible de lire config.json : %s — utilisation des défauts", e)
            return _migrate_from_env()

    # Fichier absent → migration depuis .env
    return _migrate_from_env()


def save_config(config: SetupConfig, config_path: Path | None = None) -> bool:
    """Sauvegarde la configuration dans le fichier JSON.

    Crée le répertoire ~/.obspilot/ si nécessaire.
    Retourne True si succès, False sinon.
    """
    path = config_path or get_config_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(asdict(config), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return True
    except OSError as e:
        logger.warning("Impossible de sauvegarder config.json : %s", e)
        return False


def _migrate_from_env() -> SetupConfig:
    """Crée un SetupConfig initial depuis les valeurs .env (si disponibles).

    Lit directement les variables d'environnement (chargées par dotenv dans config.py).
    """
    import os

    scene = os.getenv("OBS_SCENE", "")
    main = os.getenv("OBS_MAIN_SOURCE", "")
    camera = os.getenv("OBS_CAMERA_SOURCE", "")
    top_right = os.getenv("OBS_TOP_RIGHT_SOURCE", "")

    # Si au moins une valeur est définie, c'est une migration
    if scene or main or camera or top_right:
        config = SetupConfig(
            scene_name=scene or "OBSpilot",
            main_source=main,
            camera_source=camera,
            top_right_source=top_right,
        )
        logger.info("Configuration migrée depuis .env")
        return config

    return SetupConfig()
