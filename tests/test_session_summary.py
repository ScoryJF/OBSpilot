"""Tests pour obspilot.services.session_summary."""

from unittest.mock import MagicMock

from obspilot.models.session import LayoutMode, Session
from obspilot.services.session_summary import (
    SessionSummary,
    build_session_summary,
    format_summary,
    summary_to_dict,
)


# --- Helpers ----------------------------------------------------------------

def _make_session(layout=LayoutMode.CONTENT_FULL, slide=0, connected=False):
    s = Session()
    s._layout = layout
    s._current_slide = slide
    s._connected = connected
    return s


def _make_obs_client(connected=True, rec_status=None, scene="Scène 1"):
    client = MagicMock()
    client.is_connected = connected
    client.get_record_status.return_value = rec_status
    client.get_current_scene.return_value = scene
    return client


def _make_slide_deck(count=5, is_expose=False):
    deck = MagicMock()
    deck.__len__ = MagicMock(return_value=count)
    deck.is_expose = is_expose
    return deck


# --- Tests build_session_summary -------------------------------------------

def test_summary_session_only():
    session = _make_session(layout=LayoutMode.SPLIT_50_50, slide=2)
    summary = build_session_summary(session)

    assert summary.obs_connected is False
    assert summary.recording_active is False
    assert summary.current_slide_index == 2
    assert summary.layout == "SPLIT_50_50"
    assert summary.total_slides == 0


def test_summary_with_obs_connected():
    session = _make_session()
    obs = _make_obs_client(connected=True, scene="Live")
    summary = build_session_summary(session, obs_client=obs)

    assert summary.obs_connected is True
    assert summary.current_scene == "Live"


def test_summary_with_recording():
    session = _make_session()
    obs = _make_obs_client(
        rec_status={"active": True, "paused": False, "timecode": "00:05:12"},
    )
    summary = build_session_summary(session, obs_client=obs)

    assert summary.recording_active is True
    assert summary.recording_paused is False


def test_summary_with_recording_paused():
    session = _make_session()
    obs = _make_obs_client(
        rec_status={"active": True, "paused": True, "timecode": "00:02:00"},
    )
    summary = build_session_summary(session, obs_client=obs)

    assert summary.recording_active is True
    assert summary.recording_paused is True


def test_summary_with_slide_deck():
    session = _make_session(slide=3)
    deck = _make_slide_deck(count=10, is_expose=True)
    summary = build_session_summary(session, slide_deck=deck)

    assert summary.total_slides == 10
    assert summary.expose_loaded is True
    assert summary.current_slide_index == 3


def test_summary_expose_with_slides_has_positive_total():
    """Régression : un exposé chargé avec des slides doit avoir total_slides > 0."""
    session = _make_session(slide=0)
    deck = _make_slide_deck(count=2, is_expose=True)
    summary = build_session_summary(session, slide_deck=deck)

    assert summary.total_slides == 2
    assert summary.expose_loaded is True


def test_summary_obs_disconnected():
    session = _make_session()
    obs = _make_obs_client(connected=False, scene=None)
    summary = build_session_summary(session, obs_client=obs)

    assert summary.obs_connected is False
    assert summary.current_scene is None


def test_summary_no_rec_status():
    session = _make_session()
    obs = _make_obs_client(rec_status=None)
    summary = build_session_summary(session, obs_client=obs)

    assert summary.recording_active is False
    assert summary.recording_paused is False


# --- Tests summary_to_dict -------------------------------------------------

def test_summary_to_dict():
    summary = SessionSummary(
        obs_connected=True,
        recording_active=True,
        recording_paused=False,
        current_slide_index=0,
        total_slides=5,
        expose_loaded=False,
        layout="CONTENT_FULL",
        current_scene="Main",
    )
    d = summary_to_dict(summary)

    assert d["obs_connected"] is True
    assert d["recording_active"] is True
    assert d["total_slides"] == 5
    assert d["current_scene"] == "Main"
    assert len(d) == 8


# --- Tests format_summary --------------------------------------------------

def test_format_connected_recording():
    summary = SessionSummary(
        obs_connected=True,
        recording_active=True,
        recording_paused=False,
        current_slide_index=2,
        total_slides=10,
        expose_loaded=True,
        layout="CAMERA_CORNER",
        current_scene="Live",
    )
    text = format_summary(summary)

    assert "connecté" in text
    assert "Live" in text
    assert "en cours" in text
    assert "CAMERA_CORNER" in text
    assert "3/10" in text
    assert "exposé" in text


def test_format_disconnected_no_slides():
    summary = SessionSummary()
    text = format_summary(summary)

    assert "déconnecté" in text
    assert "inactif" in text
    assert "aucune chargée" in text


def test_format_recording_paused():
    summary = SessionSummary(
        obs_connected=True,
        recording_active=True,
        recording_paused=True,
    )
    text = format_summary(summary)

    assert "en pause" in text


def test_format_folder_slides():
    summary = SessionSummary(
        current_slide_index=0,
        total_slides=3,
        expose_loaded=False,
    )
    text = format_summary(summary)

    assert "1/3" in text
    assert "dossier" in text
