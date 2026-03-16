"""
Prochaine action recommandée (Phase 5 roadmap).

Détermine l'action unique la plus importante à partir des diagnostics
et recommandations. La logique de priorité est simple et explicite :

1. Erreurs diagnostics (les plus urgentes)
2. Warnings diagnostics
3. Recommandations (dans l'ordre du registre)

Ce module est sans effet de bord.
"""

from __future__ import annotations

from dataclasses import dataclass

from obspilot.services.diagnostics import DiagnosticWarning, Severity, run_diagnostics
from obspilot.services.recommendations import Recommendation, get_recommendations
from obspilot.services.session_summary import SessionSummary

# Priorité des sévérités (plus bas = plus urgent)
_SEVERITY_PRIORITY = {
    Severity.ERROR: 0,
    Severity.WARNING: 1,
    Severity.INFO: 2,
}


@dataclass(frozen=True, slots=True)
class NextAction:
    """Action unique la plus importante à proposer à l'utilisateur."""

    message: str
    source_id: str
    kind: str  # "error", "warning", "recommendation"


def determine_next_action(summary: SessionSummary) -> NextAction | None:
    """
    Détermine la prochaine action à proposer.

    Priorité : erreurs > warnings > recommandations.
    Retourne None si tout va bien et qu'il n'y a rien à suggérer.
    """
    warnings = run_diagnostics(summary)
    recs = get_recommendations(summary)

    # 1. Chercher le diagnostic le plus urgent
    best_warning = _pick_top_warning(warnings)
    if best_warning is not None:
        kind = best_warning.severity.value  # "error" ou "warning"
        return NextAction(
            message=best_warning.message,
            source_id=best_warning.rule_id,
            kind=kind,
        )

    # 2. Première recommandation (l'ordre du registre définit la priorité)
    if recs:
        return NextAction(
            message=recs[0].message,
            source_id=recs[0].rule_id,
            kind="recommendation",
        )

    return None


def _pick_top_warning(warnings: list[DiagnosticWarning]) -> DiagnosticWarning | None:
    """Retourne le warning le plus urgent (erreur > warning), ignore les INFO."""
    candidates = [w for w in warnings if w.severity != Severity.INFO]
    if not candidates:
        return None
    candidates.sort(key=lambda w: _SEVERITY_PRIORITY[w.severity])
    return candidates[0]


def format_next_action(action: NextAction | None) -> str:
    """Retourne l'action suivante sous forme lisible."""
    if action is None:
        return "Tout est prêt."
    prefix = {
        "error": "⚠",
        "warning": "⚡",
        "recommendation": "→",
    }
    icon = prefix.get(action.kind, "→")
    return f"{icon} {action.message}"
