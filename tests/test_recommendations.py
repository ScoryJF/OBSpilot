"""Tests pour obspilot.services.recommendations."""

from obspilot.services.recommendations import (
    DEFAULT_RECOMMENDATIONS,
    Recommendation,
    format_recommendations,
    get_recommendations,
    recommend_camera_layout,
    recommend_connect_obs,
    recommend_content_layout,
    recommend_load_slides,
    recommend_resume_recording,
    recommend_start_recording,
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


# --- Tests règles individuelles --------------------------------------------

class TestRecommendConnectObs:

    def test_triggers_when_disconnected(self):
        r = recommend_connect_obs(_summary(obs_connected=False))
        assert r is not None
        assert r.rule_id == "connect_obs"

    def test_silent_when_connected(self):
        assert recommend_connect_obs(_summary(obs_connected=True)) is None


class TestRecommendLoadSlides:

    def test_triggers_when_no_slides(self):
        r = recommend_load_slides(_summary(total_slides=0))
        assert r is not None
        assert r.rule_id == "load_slides"

    def test_silent_when_slides_loaded(self):
        assert recommend_load_slides(_summary(total_slides=3)) is None


class TestRecommendContentLayout:

    def test_triggers_camera_full_with_slides(self):
        r = recommend_content_layout(_summary(layout="CAMERA_FULL", total_slides=5))
        assert r is not None
        assert r.rule_id == "switch_to_content"

    def test_silent_split_layout(self):
        assert recommend_content_layout(_summary(layout="SPLIT_50_50")) is None

    def test_silent_no_slides(self):
        assert recommend_content_layout(
            _summary(layout="CAMERA_FULL", total_slides=0)
        ) is None


class TestRecommendCameraLayout:

    def test_triggers_content_full_with_obs(self):
        r = recommend_camera_layout(
            _summary(obs_connected=True, layout="CONTENT_FULL", total_slides=5)
        )
        assert r is not None
        assert r.rule_id == "add_camera"

    def test_silent_when_disconnected(self):
        assert recommend_camera_layout(
            _summary(obs_connected=False, layout="CONTENT_FULL")
        ) is None

    def test_silent_camera_layout(self):
        assert recommend_camera_layout(
            _summary(layout="CAMERA_CORNER")
        ) is None

    def test_silent_no_slides(self):
        assert recommend_camera_layout(
            _summary(layout="CONTENT_FULL", total_slides=0)
        ) is None


class TestRecommendResumeRecording:

    def test_triggers_when_paused(self):
        r = recommend_resume_recording(
            _summary(recording_active=True, recording_paused=True)
        )
        assert r is not None
        assert r.rule_id == "resume_recording"

    def test_silent_when_recording(self):
        assert recommend_resume_recording(
            _summary(recording_active=True, recording_paused=False)
        ) is None

    def test_silent_when_stopped(self):
        assert recommend_resume_recording(
            _summary(recording_active=False, recording_paused=False)
        ) is None


class TestRecommendStartRecording:

    def test_triggers_when_ready(self):
        r = recommend_start_recording(
            _summary(obs_connected=True, total_slides=5, recording_active=False)
        )
        assert r is not None
        assert r.rule_id == "start_recording"

    def test_silent_already_recording(self):
        assert recommend_start_recording(
            _summary(recording_active=True)
        ) is None

    def test_silent_no_obs(self):
        assert recommend_start_recording(
            _summary(obs_connected=False)
        ) is None

    def test_silent_no_slides(self):
        assert recommend_start_recording(
            _summary(total_slides=0)
        ) is None


# --- Tests get_recommendations ---------------------------------------------

class TestGetRecommendations:

    def test_ready_session(self):
        """Session prête : suggestions de caméra et d'enregistrement."""
        recs = get_recommendations(_summary())
        ids = {r.rule_id for r in recs}
        assert "connect_obs" not in ids
        assert "load_slides" not in ids
        # Devrait suggérer caméra et enregistrement
        assert "add_camera" in ids
        assert "start_recording" in ids

    def test_empty_session(self):
        """Session vide : connexion et slides suggérées."""
        s = _summary(obs_connected=False, total_slides=0)
        recs = get_recommendations(s)
        ids = {r.rule_id for r in recs}
        assert "connect_obs" in ids
        assert "load_slides" in ids

    def test_custom_rules(self):
        recs = get_recommendations(
            _summary(obs_connected=False),
            rules=[recommend_connect_obs],
        )
        assert len(recs) == 1

    def test_empty_rules(self):
        assert get_recommendations(_summary(), rules=[]) == []

    def test_default_rules_count(self):
        assert len(DEFAULT_RECOMMENDATIONS) == 6


# --- Tests format_recommendations ------------------------------------------

class TestFormatRecommendations:

    def test_no_recommendations(self):
        assert format_recommendations([]) == "Aucune suggestion."

    def test_single(self):
        r = Recommendation("test", "Faire ceci.", "Parce que cela.")
        text = format_recommendations([r])
        assert "→ Faire ceci." in text
        assert "(Parce que cela.)" in text

    def test_multiple(self):
        recs = [
            Recommendation("a", "Conseil A.", "Raison A."),
            Recommendation("b", "Conseil B.", "Raison B."),
        ]
        text = format_recommendations(recs)
        assert "Conseil A." in text
        assert "Conseil B." in text

    def test_recommendation_is_frozen(self):
        r = Recommendation("x", "msg", "why")
        try:
            r.message = "autre"
            assert False, "Should have raised"
        except AttributeError:
            pass
