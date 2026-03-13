"""Auto-setup de la scène OBS — création et peuplement automatique.

Détecte les sources existantes dans OBS, crée la scène si absente,
et ajoute les sources configurées à la scène si elles n'y sont pas déjà.

Ne crée jamais de nouveaux inputs OBS (webcam, capture, etc.).
Ne change jamais la scène programme automatiquement.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from obspilot.obs_client import OBSClient
from obspilot.services.setup_config import SetupConfig

logger = logging.getLogger("obspilot.auto_setup")

# Mapping rôle → kinds OBS à détecter (ordre de priorité)
_ROLE_KINDS: dict[str, list[str]] = {
    "main_source": ["window_capture", "display_capture", "browser_source"],
    "camera_source": ["dshow_input", "v4l2_input"],
}


@dataclass
class AutoSetupResult:
    """Résultat de l'auto-setup OBS."""

    scene_created: bool = False
    sources_added: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def detect_sources(obs_client: OBSClient, config: SetupConfig) -> dict[str, str]:
    """Détecte les sources OBS disponibles pour compléter ou corriger le config.

    Ré-détecte si :
    - le champ est vide
    - la source configurée n'existe pas dans OBS (introuvable)

    Ne touche pas aux champs dont la source existe dans OBS.
    Retourne un dict des champs complétés {field_name: source_name}.
    Ne modifie pas le config — l'appelant décide de l'appliquer.
    """
    if not obs_client.is_connected:
        return {}

    all_inputs = obs_client.get_input_list()
    if not all_inputs:
        # OBS connecté mais liste vide → probablement pas encore prêt (code 207).
        # Ne pas ré-détecter pour éviter d'écraser des sources valides.
        return {}
    detected: dict[str, str] = {}

    for role, kinds in _ROLE_KINDS.items():
        current = getattr(config, role, "")

        # Source valide → ne pas toucher
        if current and current in all_inputs:
            continue

        if current:
            logger.info(
                "Source configurée « %s » (%s) introuvable, ré-détection",
                current, role,
            )

        # Chercher le premier input disponible parmi les kinds prioritaires
        for kind in kinds:
            inputs = obs_client.get_input_list(kind)
            if inputs:
                detected[role] = inputs[0]
                logger.info("Source détectée pour %s : « %s » (kind=%s)", role, inputs[0], kind)
                break

    return detected


def run_auto_setup(obs_client: OBSClient, config: SetupConfig) -> AutoSetupResult:
    """Exécute l'auto-setup complet de la scène OBS.

    1. Vérifie/crée la scène configurée
    2. Ajoute les sources configurées si absentes de la scène

    Ne lève jamais d'exception. Retourne un résultat avec warnings et errors.
    """
    result = AutoSetupResult()

    # Vérification connexion
    if not obs_client.is_connected:
        result.errors.append("OBS non connecté")
        return result

    scene_name = config.scene_name
    if not scene_name:
        result.errors.append("Aucun nom de scène configuré")
        return result

    # Étape 1 : vérifier/créer la scène
    if not obs_client.scene_exists(scene_name):
        if obs_client.create_scene(scene_name):
            result.scene_created = True
            logger.info("Scène « %s » créée", scene_name)
        else:
            result.errors.append(f"Impossible de créer la scène « {scene_name} »")
            return result

    # Étape 2 : récupérer les inputs existants dans OBS et les items de la scène
    all_inputs = obs_client.get_input_list()
    scene_items = obs_client.get_scene_item_list(scene_name)
    items_in_scene = {item.get("sourceName", "") for item in scene_items}

    # Étape 3 : ajouter les sources configurées si absentes
    sources_to_check = [
        ("main_source", config.main_source),
        ("camera_source", config.camera_source),
        ("top_right_source", config.top_right_source),
    ]

    for label, source_name in sources_to_check:
        if not source_name:
            continue

        if source_name in items_in_scene:
            logger.debug("Source « %s » déjà dans la scène", source_name)
            continue

        if source_name not in all_inputs:
            result.warnings.append(
                f"Source « {source_name} » ({label}) introuvable dans OBS"
            )
            continue

        item_id = obs_client.create_scene_item(scene_name, source_name)
        if item_id is not None:
            result.sources_added.append(source_name)
            logger.info("Source « %s » ajoutée à la scène « %s »", source_name, scene_name)
        else:
            result.errors.append(
                f"Impossible d'ajouter « {source_name} » à la scène « {scene_name} »"
            )

    return result
