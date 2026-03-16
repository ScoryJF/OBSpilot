"""
Détection d'incohérences simples (Phase 4 roadmap).

Chaque règle est une fonction pure qui prend un SessionSummary
et retourne un DiagnosticWarning ou None.

Les règles doivent être :
- simples et explicables
- prudentes (pas de faux positifs agressifs)
- faciles à désactiver

Ce module est sans effet de bord.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Callable

from obspilot.services.session_summary import SessionSummary


class Severity(Enum):
    """Niveau de sévérité d'un diagnostic."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class DiagnosticWarning:
    """Un avertissement produit par une règle de diagnostic."""

    rule_id: str
    severity: Severity
    message: str


# Type d'une règle : fonction pure SessionSummary -> DiagnosticWarning | None
DiagnosticRule = Callable[[SessionSummary], DiagnosticWarning | None]


# ---------------------------------------------------------------------------
# Règles
# ---------------------------------------------------------------------------

def check_obs_disconnected(summary: SessionSummary) -> DiagnosticWarning | None:
    """OBS doit être connecté pour que l'application fonctionne."""
    if not summary.obs_connected:
        return DiagnosticWarning(
            rule_id="obs_disconnected",
            severity=Severity.ERROR,
            message="OBS n'est pas connecté.",
        )
    return None


def check_no_scene(summary: SessionSummary) -> DiagnosticWarning | None:
    """Une scène active est nécessaire pour la diffusion."""
    if summary.obs_connected and not summary.current_scene:
        return DiagnosticWarning(
            rule_id="no_scene",
            severity=Severity.WARNING,
            message="Aucune scène active détectée dans OBS.",
        )
    return None


def check_recording_without_obs(summary: SessionSummary) -> DiagnosticWarning | None:
    """Incohérence : enregistrement actif mais OBS déconnecté."""
    if summary.recording_active and not summary.obs_connected:
        return DiagnosticWarning(
            rule_id="recording_without_obs",
            severity=Severity.ERROR,
            message="Enregistrement marqué actif mais OBS est déconnecté.",
        )
    return None


def check_no_slides(summary: SessionSummary) -> DiagnosticWarning | None:
    """Aucun contenu slide chargé."""
    if summary.total_slides == 0:
        return DiagnosticWarning(
            rule_id="no_slides",
            severity=Severity.INFO,
            message="Aucune slide chargée.",
        )
    return None


def check_slide_index_out_of_range(summary: SessionSummary) -> DiagnosticWarning | None:
    """L'index de slide courant dépasse le nombre de slides."""
    if summary.total_slides > 0 and summary.current_slide_index is not None:
        if summary.current_slide_index >= summary.total_slides:
            return DiagnosticWarning(
                rule_id="slide_out_of_range",
                severity=Severity.WARNING,
                message=(
                    f"Slide courante ({summary.current_slide_index + 1}) "
                    f"dépasse le total ({summary.total_slides})."
                ),
            )
    return None


def check_camera_layout_without_obs(summary: SessionSummary) -> DiagnosticWarning | None:
    """Layout caméra actif sans connexion OBS (pas d'aperçu possible)."""
    camera_layouts = {"CAMERA_FULL", "CAMERA_CORNER", "SPLIT_50_50"}
    if summary.layout in camera_layouts and not summary.obs_connected:
        return DiagnosticWarning(
            rule_id="camera_layout_no_obs",
            severity=Severity.WARNING,
            message=(
                f"Layout {summary.layout} utilise la caméra "
                f"mais OBS n'est pas connecté."
            ),
        )
    return None


# ---------------------------------------------------------------------------
# Registre et exécution
# ---------------------------------------------------------------------------

DEFAULT_RULES: list[DiagnosticRule] = [
    check_obs_disconnected,
    check_no_scene,
    check_recording_without_obs,
    check_no_slides,
    check_slide_index_out_of_range,
    check_camera_layout_without_obs,
]


def run_diagnostics(
    summary: SessionSummary,
    rules: list[DiagnosticRule] | None = None,
) -> list[DiagnosticWarning]:
    """
    Exécute les règles de diagnostic sur un SessionSummary.

    Parameters
    ----------
    summary : SessionSummary
    rules : list[DiagnosticRule] | None
        Liste de règles à exécuter. Si None, utilise DEFAULT_RULES.

    Returns
    -------
    list[DiagnosticWarning]
        Avertissements détectés (peut être vide).
    """
    if rules is None:
        rules = DEFAULT_RULES
    warnings = []
    for rule in rules:
        result = rule(summary)
        if result is not None:
            warnings.append(result)
    return warnings


def format_warnings(warnings: list[DiagnosticWarning]) -> str:
    """Retourne les avertissements sous forme lisible."""
    if not warnings:
        return "Aucun problème détecté."
    lines = []
    for w in warnings:
        tag = w.severity.value.upper()
        lines.append(f"[{tag}] {w.message}")
    return "\n".join(lines)
