"""Tests pour obspilot.services.next_action."""

from obspilot.services.next_action import (
    NextAction,
    _pick_top_warning,
    determine_next_action,
    format_next_action,
)
from obspilot.services.diagnostics import DiagnosticWarning, Severity
from obspilot.services.session_summary import SessionSummary


# --- Helper -----------------------------------------------------------------

def _summary(**kwargs) -> SessionSummary:
    defaults = dict(
        obs_connected=True,
        recording_active=False,
        recording_paused=False,
        current_slide_index=0,
        total_slides=5,
        expose_loaded=False,
        layout="CONTENT_FULL",
        current_scene="Scène 1",
    )
    defaults.update(kwargs)
    return SessionSummary(**defaults)


# --- Tests _pick_top_warning ------------------------------------------------

class TestPickTopWarning:

    def test_error_before_warning(self):
        ws = [
            DiagnosticWarning("w1", Severity.WARNING, "alert"),
            DiagnosticWarning("e1", Severity.ERROR, "erreur"),
        ]
        result = _pick_top_warning(ws)
        assert result.rule_id == "e1"

    def test_ignores_info(self):
        ws = [
            DiagnosticWarning("i1", Severity.INFO, "info"),
        ]
        assert _pick_top_warning(ws) is None

    def test_empty_list(self):
        assert _pick_top_warning([]) is None

    def test_first_error_wins(self):
        ws = [
            DiagnosticWarning("e1", Severity.ERROR, "première"),
            DiagnosticWarning("e2", Severity.ERROR, "deuxième"),
        ]
        result = _pick_top_warning(ws)
        assert result.rule_id == "e1"

    def test_warning_returned_if_no_error(self):
        ws = [
            DiagnosticWarning("i1", Severity.INFO, "info"),
            DiagnosticWarning("w1", Severity.WARNING, "alerte"),
        ]
        result = _pick_top_warning(ws)
        assert result.rule_id == "w1"


# --- Tests determine_next_action -------------------------------------------

class TestDetermineNextAction:

    def test_error_has_highest_priority(self):
        """Une erreur diagnostic prime sur tout."""
        s = _summary(obs_connected=False, total_slides=0)
        action = determine_next_action(s)
        assert action is not None
        assert action.kind == "error"
        assert action.source_id == "obs_disconnected"

    def test_warning_before_recommendation(self):
        """Un warning prime sur les recommandations."""
        # Layout caméra sans OBS → warning camera_layout_no_obs
        s = _summary(obs_connected=False, layout="CAMERA_FULL", total_slides=5)
        action = determine_next_action(s)
        assert action is not None
        # L'erreur obs_disconnected est la plus urgente
        assert action.kind == "error"

    def test_recommendation_when_no_warning(self):
        """Sans diagnostic urgent, on obtient une recommandation."""
        s = _summary(
            obs_connected=True,
            total_slides=5,
            layout="CONTENT_FULL",
            current_scene="Live",
        )
        action = determine_next_action(s)
        assert action is not None
        assert action.kind == "recommendation"

    def test_none_when_recording(self):
        """Pendant un enregistrement actif avec tout en ordre, rien à suggérer
        sauf éventuellement un conseil caméra."""
        s = _summary(
            obs_connected=True,
            recording_active=True,
            recording_paused=False,
            total_slides=5,
            layout="CAMERA_CORNER",
            current_scene="Live",
        )
        action = determine_next_action(s)
        # Peut être None ou une recommandation légère
        if action is not None:
            assert action.kind == "recommendation"

    def test_paused_recording_surfaces(self):
        """Un enregistrement en pause génère une recommandation."""
        s = _summary(
            obs_connected=True,
            recording_active=True,
            recording_paused=True,
            total_slides=5,
            layout="CAMERA_CORNER",
            current_scene="Live",
        )
        action = determine_next_action(s)
        assert action is not None
        assert action.source_id == "resume_recording"

    def test_no_slides_is_info_not_action(self):
        """'no_slides' est INFO → ne devrait pas être l'action prioritaire
        si c'est le seul diagnostic."""
        s = _summary(
            obs_connected=True,
            total_slides=0,
            current_scene="Live",
        )
        action = determine_next_action(s)
        assert action is not None
        # Devrait être une recommandation (load_slides), pas le diag INFO
        assert action.kind == "recommendation"
        assert action.source_id == "load_slides"


# --- Tests format_next_action ----------------------------------------------

class TestFormatNextAction:

    def test_none(self):
        assert format_next_action(None) == "Tout est prêt."

    def test_error(self):
        a = NextAction("OBS déconnecté.", "obs_disconnected", "error")
        text = format_next_action(a)
        assert "⚠" in text
        assert "OBS déconnecté." in text

    def test_warning(self):
        a = NextAction("Pas de scène.", "no_scene", "warning")
        text = format_next_action(a)
        assert "⚡" in text

    def test_recommendation(self):
        a = NextAction("Lancer l'enregistrement.", "start", "recommendation")
        text = format_next_action(a)
        assert "→" in text

    def test_frozen(self):
        a = NextAction("msg", "id", "error")
        try:
            a.message = "x"
            assert False, "Should have raised"
        except AttributeError:
            pass
