"""Tests pour obspilot.services.diagnostics."""

from obspilot.services.diagnostics import (
    DEFAULT_RULES,
    DiagnosticWarning,
    Severity,
    check_camera_layout_without_obs,
    check_no_scene,
    check_no_slides,
    check_obs_disconnected,
    check_recording_without_obs,
    check_slide_index_out_of_range,
    format_warnings,
    run_diagnostics,
)
from obspilot.services.session_summary import SessionSummary


# --- Helpers ----------------------------------------------------------------

def _summary(**kwargs) -> SessionSummary:
    """Crée un SessionSummary avec des valeurs par défaut saines."""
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


# --- Tests règles individuelles --------------------------------------------

class TestCheckObsDisconnected:

    def test_triggers_when_disconnected(self):
        w = check_obs_disconnected(_summary(obs_connected=False))
        assert w is not None
        assert w.rule_id == "obs_disconnected"
        assert w.severity == Severity.ERROR

    def test_silent_when_connected(self):
        assert check_obs_disconnected(_summary(obs_connected=True)) is None


class TestCheckNoScene:

    def test_triggers_when_connected_no_scene(self):
        w = check_no_scene(_summary(obs_connected=True, current_scene=None))
        assert w is not None
        assert w.rule_id == "no_scene"
        assert w.severity == Severity.WARNING

    def test_silent_when_scene_present(self):
        assert check_no_scene(_summary(current_scene="Live")) is None

    def test_silent_when_disconnected(self):
        """Pas de warning scene si OBS est déconnecté (autre règle couvre ça)."""
        assert check_no_scene(_summary(obs_connected=False, current_scene=None)) is None


class TestCheckRecordingWithoutObs:

    def test_triggers_when_recording_but_disconnected(self):
        w = check_recording_without_obs(
            _summary(recording_active=True, obs_connected=False)
        )
        assert w is not None
        assert w.rule_id == "recording_without_obs"
        assert w.severity == Severity.ERROR

    def test_silent_when_recording_and_connected(self):
        assert check_recording_without_obs(
            _summary(recording_active=True, obs_connected=True)
        ) is None

    def test_silent_when_not_recording(self):
        assert check_recording_without_obs(
            _summary(recording_active=False, obs_connected=False)
        ) is None


class TestCheckNoSlides:

    def test_triggers_when_no_slides(self):
        w = check_no_slides(_summary(total_slides=0))
        assert w is not None
        assert w.rule_id == "no_slides"
        assert w.severity == Severity.INFO

    def test_silent_when_slides_loaded(self):
        assert check_no_slides(_summary(total_slides=3)) is None


class TestCheckSlideIndexOutOfRange:

    def test_triggers_when_index_exceeds_total(self):
        w = check_slide_index_out_of_range(
            _summary(current_slide_index=10, total_slides=5)
        )
        assert w is not None
        assert w.rule_id == "slide_out_of_range"
        assert w.severity == Severity.WARNING
        assert "11" in w.message  # affiché en 1-indexed
        assert "5" in w.message

    def test_silent_when_index_valid(self):
        assert check_slide_index_out_of_range(
            _summary(current_slide_index=4, total_slides=5)
        ) is None

    def test_silent_when_no_slides(self):
        assert check_slide_index_out_of_range(
            _summary(current_slide_index=0, total_slides=0)
        ) is None

    def test_silent_when_index_is_none(self):
        assert check_slide_index_out_of_range(
            _summary(current_slide_index=None, total_slides=5)
        ) is None


class TestCheckCameraLayoutWithoutObs:

    def test_triggers_camera_full(self):
        w = check_camera_layout_without_obs(
            _summary(layout="CAMERA_FULL", obs_connected=False)
        )
        assert w is not None
        assert w.rule_id == "camera_layout_no_obs"
        assert "CAMERA_FULL" in w.message

    def test_triggers_camera_corner(self):
        w = check_camera_layout_without_obs(
            _summary(layout="CAMERA_CORNER", obs_connected=False)
        )
        assert w is not None

    def test_triggers_split(self):
        w = check_camera_layout_without_obs(
            _summary(layout="SPLIT_50_50", obs_connected=False)
        )
        assert w is not None

    def test_silent_content_full(self):
        assert check_camera_layout_without_obs(
            _summary(layout="CONTENT_FULL", obs_connected=False)
        ) is None

    def test_silent_when_connected(self):
        assert check_camera_layout_without_obs(
            _summary(layout="CAMERA_FULL", obs_connected=True)
        ) is None


# --- Tests run_diagnostics -------------------------------------------------

class TestRunDiagnostics:

    def test_healthy_session_no_warnings(self):
        """Une session saine ne produit aucun avertissement."""
        warnings = run_diagnostics(_summary())
        assert warnings == []

    def test_multiple_warnings(self):
        """Plusieurs règles peuvent se déclencher simultanément."""
        s = _summary(
            obs_connected=False,
            total_slides=0,
            layout="CAMERA_FULL",
        )
        warnings = run_diagnostics(s)
        ids = {w.rule_id for w in warnings}
        assert "obs_disconnected" in ids
        assert "no_slides" in ids
        assert "camera_layout_no_obs" in ids

    def test_custom_rules(self):
        """On peut passer un sous-ensemble de règles."""
        warnings = run_diagnostics(
            _summary(obs_connected=False),
            rules=[check_obs_disconnected],
        )
        assert len(warnings) == 1
        assert warnings[0].rule_id == "obs_disconnected"

    def test_empty_rules(self):
        warnings = run_diagnostics(_summary(), rules=[])
        assert warnings == []

    def test_default_rules_count(self):
        """Vérifie que le registre par défaut contient bien 6 règles."""
        assert len(DEFAULT_RULES) == 6


# --- Tests format_warnings -------------------------------------------------

class TestFormatWarnings:

    def test_no_warnings(self):
        assert format_warnings([]) == "Aucun problème détecté."

    def test_single_warning(self):
        w = DiagnosticWarning("test", Severity.ERROR, "Problème critique.")
        text = format_warnings([w])
        assert "[ERROR]" in text
        assert "Problème critique." in text

    def test_multiple_warnings(self):
        ws = [
            DiagnosticWarning("a", Severity.INFO, "Info."),
            DiagnosticWarning("b", Severity.WARNING, "Attention."),
        ]
        text = format_warnings(ws)
        assert "[INFO]" in text
        assert "[WARNING]" in text
        assert text.count("\n") == 1

    def test_warning_is_frozen(self):
        """DiagnosticWarning est immutable."""
        w = DiagnosticWarning("x", Severity.INFO, "msg")
        try:
            w.message = "autre"  # type: ignore[misc]
            assert False, "Should have raised"
        except AttributeError:
            pass
