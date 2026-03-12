"""
Mode de présentation (Phase 6 roadmap).

Détermine un mode simple à partir de l'état courant de la session.
Le mode permet à l'interface d'adapter son comportement et son affichage
selon la phase dans laquelle se trouve le présentateur.

Modes :
- IDLE       : rien de prêt (pas de slides, pas d'OBS)
- PREPARING  : slides chargées, pas encore en enregistrement
- LIVE       : enregistrement en cours
- PAUSED     : enregistrement en pause
- REVIEW     : enregistrement terminé, slides encore chargées

Ce module est sans effet de bord.
"""

from __future__ import annotations

from enum import Enum

from obspilot.services.session_summary import SessionSummary


class PresentationMode(Enum):
    """Phase de présentation courante."""

    IDLE = "idle"
    PREPARING = "preparing"
    LIVE = "live"
    PAUSED = "paused"
    REVIEW = "review"


# Libellés lisibles
_MODE_LABELS: dict[PresentationMode, str] = {
    PresentationMode.IDLE: "En attente",
    PresentationMode.PREPARING: "Préparation",
    PresentationMode.LIVE: "En direct",
    PresentationMode.PAUSED: "En pause",
    PresentationMode.REVIEW: "Relecture",
}

# Icônes
_MODE_ICONS: dict[PresentationMode, str] = {
    PresentationMode.IDLE: "⏸",
    PresentationMode.PREPARING: "🎬",
    PresentationMode.LIVE: "🔴",
    PresentationMode.PAUSED: "⏯",
    PresentationMode.REVIEW: "📋",
}


def determine_mode(summary: SessionSummary) -> PresentationMode:
    """
    Détermine le mode de présentation à partir de l'état courant.

    Priorité (première condition vraie gagne) :
    1. Enregistrement en pause → PAUSED
    2. Enregistrement actif → LIVE
    3. Slides chargées et OBS connecté → PREPARING
    4. Slides chargées sans OBS → PREPARING (on peut préparer sans OBS)
    5. Rien de prêt → IDLE
    """
    if summary.recording_active and summary.recording_paused:
        return PresentationMode.PAUSED

    if summary.recording_active:
        return PresentationMode.LIVE

    if summary.total_slides > 0:
        return PresentationMode.PREPARING

    return PresentationMode.IDLE


def determine_mode_with_history(
    summary: SessionSummary,
    previous_mode: PresentationMode | None = None,
) -> PresentationMode:
    """
    Détermine le mode en tenant compte du mode précédent.

    Permet de détecter la transition LIVE → REVIEW :
    si on était en LIVE ou PAUSED et que l'enregistrement s'arrête
    avec des slides encore chargées, on passe en REVIEW.
    """
    current = determine_mode(summary)

    if (previous_mode in (PresentationMode.LIVE, PresentationMode.PAUSED)
            and current == PresentationMode.PREPARING):
        return PresentationMode.REVIEW

    return current


def format_mode(mode: PresentationMode) -> str:
    """Retourne le mode sous forme lisible avec icône."""
    icon = _MODE_ICONS.get(mode, "")
    label = _MODE_LABELS.get(mode, mode.value)
    return f"{icon} {label}"
