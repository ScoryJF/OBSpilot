"""Tests pour obspilot.services.presentation_mode."""

from obspilot.services.presentation_mode import (
    PresentationMode,
    determine_mode,
    determine_mode_with_history,
    format_mode,
)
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


# --- Tests determine_mode ---------------------------------------------------

class TestDetermineMode:

    def test_idle_nothing_loaded(self):
        s = _summary(obs_connected=False, total_slides=0)
        assert determine_mode(s) == PresentationMode.IDLE

    def test_idle_obs_only(self):
        """OBS connecté mais aucune slide → IDLE."""
        s = _summary(obs_connected=True, total_slides=0)
        assert determine_mode(s) == PresentationMode.IDLE

    def test_preparing_slides_no_obs(self):
        """Slides chargées sans OBS → PREPARING quand même."""
        s = _summary(obs_connected=False, total_slides=5)
        assert determine_mode(s) == PresentationMode.PREPARING

    def test_preparing_slides_and_obs(self):
        s = _summary(obs_connected=True, total_slides=5)
        assert determine_mode(s) == PresentationMode.PREPARING

    def test_live_recording(self):
        s = _summary(recording_active=True, recording_paused=False)
        assert determine_mode(s) == PresentationMode.LIVE

    def test_paused_recording(self):
        s = _summary(recording_active=True, recording_paused=True)
        assert determine_mode(s) == PresentationMode.PAUSED

    def test_live_priority_over_preparing(self):
        """Enregistrement actif prime sur slides chargées."""
        s = _summary(recording_active=True, total_slides=10)
        assert determine_mode(s) == PresentationMode.LIVE

    def test_paused_priority_over_live(self):
        """Pause prime sur live."""
        s = _summary(recording_active=True, recording_paused=True, total_slides=10)
        assert determine_mode(s) == PresentationMode.PAUSED

    def test_expose_counts_as_slides(self):
        s = _summary(total_slides=3, expose_loaded=True)
        assert determine_mode(s) == PresentationMode.PREPARING


# --- Tests determine_mode_with_history --------------------------------------

class TestDetermineModeWithHistory:

    def test_no_history_same_as_determine(self):
        s = _summary(total_slides=5)
        assert determine_mode_with_history(s) == PresentationMode.PREPARING

    def test_live_to_review(self):
        """Arrêt d'enregistrement avec slides → REVIEW."""
        s = _summary(recording_active=False, total_slides=5)
        mode = determine_mode_with_history(s, previous_mode=PresentationMode.LIVE)
        assert mode == PresentationMode.REVIEW

    def test_paused_to_review(self):
        """Arrêt depuis pause avec slides → REVIEW."""
        s = _summary(recording_active=False, total_slides=5)
        mode = determine_mode_with_history(s, previous_mode=PresentationMode.PAUSED)
        assert mode == PresentationMode.REVIEW

    def test_preparing_stays_preparing(self):
        """Pas de transition REVIEW si on n'était pas en LIVE/PAUSED."""
        s = _summary(recording_active=False, total_slides=5)
        mode = determine_mode_with_history(s, previous_mode=PresentationMode.PREPARING)
        assert mode == PresentationMode.PREPARING

    def test_live_to_idle_no_slides(self):
        """Arrêt sans slides → IDLE, pas REVIEW."""
        s = _summary(recording_active=False, total_slides=0)
        mode = determine_mode_with_history(s, previous_mode=PresentationMode.LIVE)
        assert mode == PresentationMode.IDLE

    def test_idle_to_preparing(self):
        s = _summary(total_slides=5)
        mode = determine_mode_with_history(s, previous_mode=PresentationMode.IDLE)
        assert mode == PresentationMode.PREPARING

    def test_still_live(self):
        """Toujours en enregistrement → reste LIVE."""
        s = _summary(recording_active=True, total_slides=5)
        mode = determine_mode_with_history(s, previous_mode=PresentationMode.LIVE)
        assert mode == PresentationMode.LIVE

    def test_still_paused(self):
        s = _summary(recording_active=True, recording_paused=True)
        mode = determine_mode_with_history(s, previous_mode=PresentationMode.PAUSED)
        assert mode == PresentationMode.PAUSED


# --- Tests format_mode ------------------------------------------------------

class TestFormatMode:

    def test_idle(self):
        text = format_mode(PresentationMode.IDLE)
        assert "En attente" in text

    def test_preparing(self):
        text = format_mode(PresentationMode.PREPARING)
        assert "Préparation" in text

    def test_live(self):
        text = format_mode(PresentationMode.LIVE)
        assert "En direct" in text
        assert "🔴" in text

    def test_paused(self):
        text = format_mode(PresentationMode.PAUSED)
        assert "En pause" in text

    def test_review(self):
        text = format_mode(PresentationMode.REVIEW)
        assert "Relecture" in text

    def test_all_modes_have_labels(self):
        for mode in PresentationMode:
            text = format_mode(mode)
            assert len(text) > 2
