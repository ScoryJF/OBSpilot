"""
Recommandations contextuelles (Phase 5 roadmap).

Chaque recommandation est une fonction pure qui prend un SessionSummary
et retourne un Recommendation ou None.

Les recommandations doivent être :
- contextuelles et explicables
- non intrusives (suggestions, pas d'actions automatiques)
- faciles à ignorer ou désactiver

Ce module est sans effet de bord.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from obspilot.services.session_summary import SessionSummary


@dataclass(frozen=True, slots=True)
class Recommendation:
    """Une suggestion contextuelle produite par une règle."""

    rule_id: str
    message: str
    reason: str


# Type d'une règle de recommandation
RecommendationRule = Callable[[SessionSummary], Recommendation | None]


# ---------------------------------------------------------------------------
# Règles
# ---------------------------------------------------------------------------

def recommend_connect_obs(summary: SessionSummary) -> Recommendation | None:
    """Suggère de connecter OBS si déconnecté."""
    if not summary.obs_connected:
        return Recommendation(
            rule_id="connect_obs",
            message="Connecter OBS pour activer la caméra et l'enregistrement.",
            reason="OBS n'est pas connecté.",
        )
    return None


def recommend_load_slides(summary: SessionSummary) -> Recommendation | None:
    """Suggère de charger du contenu si aucune slide n'est présente."""
    if summary.total_slides == 0:
        return Recommendation(
            rule_id="load_slides",
            message="Ouvrir un dossier ou un exposé pour charger des slides.",
            reason="Aucune slide n'est chargée.",
        )
    return None


def recommend_content_layout(summary: SessionSummary) -> Recommendation | None:
    """Suggère CONTENT_FULL quand on a des slides mais un layout caméra seule."""
    if summary.total_slides > 0 and summary.layout == "CAMERA_FULL":
        return Recommendation(
            rule_id="switch_to_content",
            message="Passer en layout Contenu ou Split pour afficher les slides.",
            reason="Des slides sont chargées mais le layout est en caméra plein écran.",
        )
    return None


def recommend_camera_layout(summary: SessionSummary) -> Recommendation | None:
    """Suggère un layout avec caméra quand OBS est connecté et layout est contenu seul."""
    if (summary.obs_connected
            and summary.total_slides > 0
            and summary.layout == "CONTENT_FULL"):
        return Recommendation(
            rule_id="add_camera",
            message="Passer en layout Caméra coin ou Split pour montrer la caméra.",
            reason="OBS est connecté mais la caméra n'est pas visible.",
        )
    return None


def recommend_resume_recording(summary: SessionSummary) -> Recommendation | None:
    """Rappelle qu'un enregistrement est en pause."""
    if summary.recording_active and summary.recording_paused:
        return Recommendation(
            rule_id="resume_recording",
            message="L'enregistrement est en pause — reprendre ou arrêter.",
            reason="L'enregistrement a été mis en pause.",
        )
    return None


def recommend_start_recording(summary: SessionSummary) -> Recommendation | None:
    """Suggère de lancer l'enregistrement quand tout est prêt."""
    if (summary.obs_connected
            and summary.total_slides > 0
            and not summary.recording_active):
        return Recommendation(
            rule_id="start_recording",
            message="Tout est prêt — lancer l'enregistrement quand vous êtes prêt.",
            reason="OBS est connecté et des slides sont chargées.",
        )
    return None


# ---------------------------------------------------------------------------
# Registre et exécution
# ---------------------------------------------------------------------------

DEFAULT_RECOMMENDATIONS: list[RecommendationRule] = [
    recommend_connect_obs,
    recommend_load_slides,
    recommend_content_layout,
    recommend_camera_layout,
    recommend_resume_recording,
    recommend_start_recording,
]


def get_recommendations(
    summary: SessionSummary,
    rules: list[RecommendationRule] | None = None,
) -> list[Recommendation]:
    """
    Produit les recommandations applicables à l'état courant.

    Parameters
    ----------
    summary : SessionSummary
    rules : list[RecommendationRule] | None
        Si None, utilise DEFAULT_RECOMMENDATIONS.

    Returns
    -------
    list[Recommendation]
    """
    if rules is None:
        rules = DEFAULT_RECOMMENDATIONS
    results = []
    for rule in rules:
        rec = rule(summary)
        if rec is not None:
            results.append(rec)
    return results


def format_recommendations(recs: list[Recommendation]) -> str:
    """Retourne les recommandations sous forme lisible."""
    if not recs:
        return "Aucune suggestion."
    lines = []
    for r in recs:
        lines.append(f"→ {r.message}")
        lines.append(f"  ({r.reason})")
    return "\n".join(lines)
