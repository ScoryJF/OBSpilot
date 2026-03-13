"""Pilotage de scène OBS — contrôleur de layout pour items de scène.

Architecture (séparation preview / rendu OBS) :
─────────────────────────────────────────────────
- OBS est le moteur de composition final (rendu réel)
- OBSpilot pilote la position/taille/visibilité des items de scène OBS
- La preview interne d'OBSpilot (ControlWindow) est un outil de contrôle
  distinct — elle ne doit pas être confondue avec la scène OBS

Ce module manipule directement les scene items OBS via WebSocket.
Il ne dessine rien dans la fenêtre preview d'OBSpilot.
Les layouts calculés ici ciblent le canvas OBS réel, pas la preview.

Deux niveaux clairement distincts :
  1. Preview de pilotage (OBSpilot) : fenêtre PresentationWindow contenant
     uniquement le contenu (slides/navigateur). Outil de contrôle.
  2. Composition finale (OBS) : scène OBS avec sources indépendantes
     (Window Capture + webcam), positionnées par ce module.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum, auto

from obspilot.models.session import LayoutMode
from obspilot.obs_client import OBSClient

logger = logging.getLogger("obspilot.composition")


# --- Modèle de layout ciblant le canvas OBS réel ----------------------------

class SlotRole(Enum):
    """Rôle d'un item dans la scène OBS."""

    MAIN_CONTENT = auto()
    CAMERA = auto()
    TOP_RIGHT = auto()
    MID_RIGHT = auto()
    OVERLAY = auto()


@dataclass
class LayoutSlot:
    """Position cible d'un item sur le canvas OBS.

    Ces coordonnées visent la scène OBS réelle, pas la preview interne.
    """

    role: SlotRole
    x: int
    y: int
    width: int
    height: int
    source_name: str = ""
    visible: bool = True


@dataclass
class SceneLayout:
    """Layout complet ciblant le canvas OBS réel.

    Décrit les positions et visibilités de tous les items de la scène OBS.
    """

    canvas_width: int
    canvas_height: int
    slots: list[LayoutSlot] = field(default_factory=list)

    def get_slot(self, role: SlotRole) -> LayoutSlot | None:
        for slot in self.slots:
            if slot.role == role:
                return slot
        return None


# --- Calcul de layout selon le mode -----------------------------------------

# Paramètres par défaut de la colonne droite
DEFAULT_RIGHT_COLUMN_WIDTH = 300
DEFAULT_CAMERA_WIDTH = 280
DEFAULT_CAMERA_BOTTOM_MARGIN = 40


def compute_scene_layout(
    canvas_width: int,
    canvas_height: int,
    layout_mode: LayoutMode,
    *,
    main_source: str = "",
    camera_source: str = "",
    top_right_source: str = "",
    right_column_width: int = DEFAULT_RIGHT_COLUMN_WIDTH,
    camera_width: int = DEFAULT_CAMERA_WIDTH,
    camera_bottom_margin: int = DEFAULT_CAMERA_BOTTOM_MARGIN,
) -> SceneLayout:
    """Calcule le layout de la scène OBS selon le mode demandé.

    Chaque mode définit quels items sont visibles et à quelle position
    sur le canvas OBS réel.

    Modes :
    - CONTENT_FULL : contenu plein écran, caméra masquée
    - CAMERA_FULL : caméra plein écran, contenu masqué
    - CAMERA_CORNER : contenu principal + caméra en colonne droite
    - SPLIT_50_50 : caméra à gauche, contenu à droite
    """
    layout = SceneLayout(
        canvas_width=canvas_width,
        canvas_height=canvas_height,
    )

    if layout_mode == LayoutMode.CONTENT_FULL:
        layout.slots.append(LayoutSlot(
            role=SlotRole.MAIN_CONTENT,
            x=0, y=0,
            width=canvas_width, height=canvas_height,
            source_name=main_source,
            visible=True,
        ))
        layout.slots.append(LayoutSlot(
            role=SlotRole.CAMERA,
            x=0, y=0, width=0, height=0,
            source_name=camera_source,
            visible=False,
        ))
        layout.slots.append(LayoutSlot(
            role=SlotRole.TOP_RIGHT,
            x=0, y=0, width=0, height=0,
            source_name=top_right_source,
            visible=False,
        ))

    elif layout_mode == LayoutMode.CAMERA_FULL:
        layout.slots.append(LayoutSlot(
            role=SlotRole.MAIN_CONTENT,
            x=0, y=0, width=0, height=0,
            source_name=main_source,
            visible=False,
        ))
        layout.slots.append(LayoutSlot(
            role=SlotRole.CAMERA,
            x=0, y=0,
            width=canvas_width, height=canvas_height,
            source_name=camera_source,
            visible=True,
        ))
        layout.slots.append(LayoutSlot(
            role=SlotRole.TOP_RIGHT,
            x=0, y=0, width=0, height=0,
            source_name=top_right_source,
            visible=False,
        ))

    elif layout_mode == LayoutMode.CAMERA_CORNER:
        content_w = canvas_width - right_column_width
        camera_h = int(camera_width * 9 / 16)
        col_margin = (right_column_width - camera_width) // 2
        camera_x = content_w + col_margin
        camera_y = canvas_height - camera_h - camera_bottom_margin

        layout.slots.append(LayoutSlot(
            role=SlotRole.MAIN_CONTENT,
            x=0, y=0,
            width=content_w, height=canvas_height,
            source_name=main_source,
            visible=True,
        ))
        layout.slots.append(LayoutSlot(
            role=SlotRole.CAMERA,
            x=camera_x, y=camera_y,
            width=camera_width, height=camera_h,
            source_name=camera_source,
            visible=True,
        ))

        # Zone au-dessus de la caméra dans la colonne droite
        top_right_height = camera_y
        top_right_visible = bool(top_right_source) and top_right_height > 0
        layout.slots.append(LayoutSlot(
            role=SlotRole.TOP_RIGHT,
            x=content_w + col_margin, y=0,
            width=camera_width,
            height=max(top_right_height, 0),
            source_name=top_right_source,
            visible=top_right_visible,
        ))

    elif layout_mode == LayoutMode.SPLIT_50_50:
        half = canvas_width // 2
        layout.slots.append(LayoutSlot(
            role=SlotRole.CAMERA,
            x=0, y=0,
            width=half, height=canvas_height,
            source_name=camera_source,
            visible=True,
        ))
        layout.slots.append(LayoutSlot(
            role=SlotRole.MAIN_CONTENT,
            x=half, y=0,
            width=canvas_width - half, height=canvas_height,
            source_name=main_source,
            visible=True,
        ))
        layout.slots.append(LayoutSlot(
            role=SlotRole.TOP_RIGHT,
            x=0, y=0, width=0, height=0,
            source_name=top_right_source,
            visible=False,
        ))

    return layout


# --- Validation du setup OBS -----------------------------------------------

@dataclass
class SetupCheck:
    """Résultat d'une vérification de setup."""

    ok: bool
    message: str


@dataclass
class SetupReport:
    """Rapport complet de validation du setup OBS."""

    checks: list[SetupCheck] = field(default_factory=list)

    @property
    def all_ok(self) -> bool:
        return all(c.ok for c in self.checks)

    @property
    def errors(self) -> list[str]:
        return [c.message for c in self.checks if not c.ok]

    @property
    def summary(self) -> str:
        if self.all_ok:
            return "Setup OBS OK"
        n = len(self.errors)
        return f"Setup OBS : {n} problème{'s' if n > 1 else ''}"


def validate_obs_setup(
    obs_client: OBSClient,
    scene_name: str,
    main_source: str = "",
    camera_source: str = "",
) -> SetupReport:
    """Valide que le setup OBS correspond à la configuration attendue.

    Vérifie :
    - Connexion OBS active
    - La scène dédiée existe
    - La source principale est présente dans la scène
    - La source caméra est présente dans la scène

    Ne fait planter rien — retourne un rapport avec les résultats.
    """
    report = SetupReport()

    if not obs_client.is_connected:
        report.checks.append(SetupCheck(False, "OBS non connecté"))
        return report
    report.checks.append(SetupCheck(True, "OBS connecté"))

    if not scene_name:
        report.checks.append(SetupCheck(False, "Aucun nom de scène configuré"))
        return report

    if not obs_client.scene_exists(scene_name):
        report.checks.append(SetupCheck(
            False, f"Scène « {scene_name} » introuvable dans OBS",
        ))
        return report
    report.checks.append(SetupCheck(True, f"Scène « {scene_name} » trouvée"))

    items = obs_client.get_scene_item_list(scene_name)
    item_names = {item.get("sourceName", "") for item in items}

    if main_source:
        if main_source in item_names:
            report.checks.append(SetupCheck(
                True, f"Source principale « {main_source} » présente",
            ))
        else:
            report.checks.append(SetupCheck(
                False, f"Source principale « {main_source} » absente de la scène",
            ))

    if camera_source:
        if camera_source in item_names:
            report.checks.append(SetupCheck(
                True, f"Source caméra « {camera_source} » présente",
            ))
        else:
            report.checks.append(SetupCheck(
                False, f"Source caméra « {camera_source} » absente de la scène",
            ))

    return report


def log_setup_report(report: SetupReport) -> None:
    """Logue le rapport de validation dans les logs applicatifs."""
    if report.all_ok:
        logger.info("Setup OBS validé : %s", report.summary)
        for check in report.checks:
            logger.debug("  ✓ %s", check.message)
    else:
        logger.warning("Setup OBS incomplet : %s", report.summary)
        for check in report.checks:
            if check.ok:
                logger.info("  ✓ %s", check.message)
            else:
                logger.warning("  ✗ %s", check.message)


# --- Application du layout à la scène OBS -----------------------------------

def _apply_item_transform(
    obs_client: OBSClient,
    scene_name: str,
    source_name: str,
    slot: LayoutSlot,
) -> bool:
    """Applique position + visibilité d'un slot à un item de scène OBS."""
    if not source_name:
        return False

    item_id = obs_client.get_scene_item_id(scene_name, source_name)
    if item_id is None:
        logger.warning(
            "Item OBS introuvable : « %s » dans « %s »",
            source_name, scene_name,
        )
        return False

    # Visibilité
    if not obs_client.set_scene_item_enabled(scene_name, item_id, slot.visible):
        logger.warning("Échec visibilité pour « %s »", source_name)
        return False

    # Si masqué, pas besoin de positionner
    if not slot.visible:
        return True

    # Transform
    transform = {
        "positionX": float(slot.x),
        "positionY": float(slot.y),
        "boundsType": "OBS_BOUNDS_SCALE_INNER",
        "boundsWidth": float(slot.width),
        "boundsHeight": float(slot.height),
        "boundsAlignment": 0,
    }

    if not obs_client.set_scene_item_transform(scene_name, item_id, transform):
        logger.warning("Échec transform pour « %s »", source_name)
        return False

    return True


def apply_scene_layout(
    obs_client: OBSClient,
    scene_name: str,
    main_source: str,
    camera_source: str,
    layout_mode: LayoutMode,
    *,
    top_right_source: str = "",
) -> bool:
    """Applique un layout complet à la scène OBS.

    Positionne et rend visible/invisible les items de scène OBS
    selon le mode de layout demandé.

    C'est la fonction principale de pilotage — elle manipule les vrais
    items de scène OBS, pas la preview interne d'OBSpilot.

    Retourne True si toutes les opérations ont réussi.
    """
    if not obs_client.is_connected:
        logger.warning("Application layout impossible : OBS non connecté")
        return False

    if not scene_name or not obs_client.scene_exists(scene_name):
        logger.warning(
            "Application layout impossible : scène « %s » introuvable",
            scene_name,
        )
        return False

    video = obs_client.get_video_settings()
    if video is None:
        logger.warning("Application layout impossible : résolution OBS indisponible")
        return False

    canvas_w = video["base_width"]
    canvas_h = video["base_height"]

    scene_layout = compute_scene_layout(
        canvas_w, canvas_h, layout_mode,
        main_source=main_source,
        camera_source=camera_source,
        top_right_source=top_right_source,
    )

    all_ok = True

    # Appliquer chaque slot qui a une source configurée
    source_map = {
        SlotRole.MAIN_CONTENT: main_source,
        SlotRole.CAMERA: camera_source,
        SlotRole.TOP_RIGHT: top_right_source,
    }

    for role, source in source_map.items():
        slot = scene_layout.get_slot(role)
        if slot and source:
            if not _apply_item_transform(obs_client, scene_name, source, slot):
                all_ok = False

    logger.info(
        "Layout %s appliqué à la scène « %s » (canvas %dx%d) — %s",
        layout_mode.name, scene_name, canvas_w, canvas_h,
        "OK" if all_ok else "erreurs",
    )
    return all_ok
