"""Composition OBS — validation et modèle de layout pour scène dédiée.

Stratégie : la composition finale repose sur une scène OBS dédiée contenant
plusieurs sources positionnées. OBSpilot ne déforme pas la source principale ;
il valide le setup OBS et fournit un modèle de layout logique extensible.

Setup OBS attendu :
- Une scène dédiée (défaut : "OBSpilot")
- Source capture principale : Window Capture de la PresentationWindow
- Source caméra : input webcam natif OBS
- Zone vide à droite réservée pour futurs éléments

Ce qu'OBSpilot gère :
- Validation que la scène et les sources existent
- Calcul du layout logique (positions/tailles de référence)
- Diagnostic de l'état du setup

Ce qu'OBS gère :
- Le rendu final de la composition
- La capture native de la webcam
- Le positionnement réel des sources (setup initial manuel ou assisté)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum, auto

from obspilot.obs_client import OBSClient

logger = logging.getLogger("obspilot.composition")


# --- Modèle de layout extensible -------------------------------------------

class SlotRole(Enum):
    """Rôle d'un bloc dans la composition."""

    MAIN_CONTENT = auto()
    CAMERA = auto()
    TOP_RIGHT = auto()
    MID_RIGHT = auto()
    OVERLAY = auto()


@dataclass
class LayoutSlot:
    """Un bloc positionné dans la composition."""

    role: SlotRole
    x: int
    y: int
    width: int
    height: int
    source_name: str = ""


@dataclass
class CompositionLayout:
    """Layout complet de la composition OBS."""

    canvas_width: int
    canvas_height: int
    right_column_width: int
    slots: list[LayoutSlot] = field(default_factory=list)

    @property
    def content_width(self) -> int:
        return self.canvas_width - self.right_column_width

    def get_slot(self, role: SlotRole) -> LayoutSlot | None:
        for slot in self.slots:
            if slot.role == role:
                return slot
        return None


def build_layout(
    canvas_width: int,
    canvas_height: int,
    *,
    right_column_width: int = 300,
    camera_width: int = 280,
    camera_bottom_margin: int = 40,
    main_source: str = "",
    camera_source: str = "",
) -> CompositionLayout:
    """Construit un layout logique de référence pour la composition.

    Ce layout ne force rien — il décrit les positions idéales.
    """
    content_width = canvas_width - right_column_width
    camera_height = int(camera_width * 9 / 16)
    col_margin = (right_column_width - camera_width) // 2
    camera_x = content_width + col_margin
    camera_y = canvas_height - camera_height - camera_bottom_margin

    layout = CompositionLayout(
        canvas_width=canvas_width,
        canvas_height=canvas_height,
        right_column_width=right_column_width,
    )

    layout.slots.append(LayoutSlot(
        role=SlotRole.MAIN_CONTENT,
        x=0, y=0,
        width=content_width, height=canvas_height,
        source_name=main_source,
    ))

    layout.slots.append(LayoutSlot(
        role=SlotRole.CAMERA,
        x=camera_x, y=camera_y,
        width=camera_width, height=camera_height,
        source_name=camera_source,
    ))

    # Zone vide réservée au-dessus de la caméra
    top_right_height = camera_y
    if top_right_height > 0:
        layout.slots.append(LayoutSlot(
            role=SlotRole.TOP_RIGHT,
            x=content_width + col_margin, y=0,
            width=camera_width, height=top_right_height,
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

    # Vérifier la connexion
    if not obs_client.is_connected:
        report.checks.append(SetupCheck(False, "OBS non connecté"))
        return report
    report.checks.append(SetupCheck(True, "OBS connecté"))

    # Vérifier la scène
    if not scene_name:
        report.checks.append(SetupCheck(False, "Aucun nom de scène configuré"))
        return report

    if not obs_client.scene_exists(scene_name):
        report.checks.append(SetupCheck(
            False, f"Scène « {scene_name} » introuvable dans OBS",
        ))
        return report
    report.checks.append(SetupCheck(True, f"Scène « {scene_name} » trouvée"))

    # Récupérer les items de la scène
    items = obs_client.get_scene_item_list(scene_name)
    item_names = {item.get("sourceName", "") for item in items}

    # Vérifier la source principale
    if main_source:
        if main_source in item_names:
            report.checks.append(SetupCheck(
                True, f"Source principale « {main_source} » présente",
            ))
        else:
            report.checks.append(SetupCheck(
                False, f"Source principale « {main_source} » absente de la scène",
            ))

    # Vérifier la source caméra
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
