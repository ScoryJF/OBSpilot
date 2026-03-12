"""Tests pour obspilot.models.session."""

import pytest

from obspilot.models.session import ContentSource, LayoutMode, Session


@pytest.fixture
def session(qapp):
    """Session fraîche pour chaque test."""
    return Session()


def test_default_values(session):
    """La session a des valeurs par défaut cohérentes."""
    assert session.layout == LayoutMode.CONTENT_FULL
    assert session.content_source == ContentSource.SLIDES
    assert session.current_slide == 0
    assert session.connected is False


def test_layout_change_emits_signal(session, qtbot):
    """Changer le layout émet un signal."""
    with qtbot.waitSignal(session.layout_changed, timeout=100):
        session.layout = LayoutMode.SPLIT_50_50
    assert session.layout == LayoutMode.SPLIT_50_50


def test_layout_no_signal_same_value(session, qtbot):
    """Pas de signal si la même valeur est assignée."""
    session.layout = LayoutMode.CONTENT_FULL  # déjà la valeur par défaut
    with qtbot.assertNotEmitted(session.layout_changed):
        session.layout = LayoutMode.CONTENT_FULL


def test_content_source_change(session, qtbot):
    """Changer la source de contenu émet un signal."""
    with qtbot.waitSignal(session.content_source_changed, timeout=100):
        session.content_source = ContentSource.BROWSER
    assert session.content_source == ContentSource.BROWSER


def test_slide_change(session, qtbot):
    """Changer la slide courante émet un signal."""
    with qtbot.waitSignal(session.slide_changed, timeout=100):
        session.current_slide = 5
    assert session.current_slide == 5


def test_connection_change(session, qtbot):
    """Changer l'état de connexion émet un signal."""
    with qtbot.waitSignal(session.connection_changed, timeout=100):
        session.connected = True
    assert session.connected is True


def test_layout_modes():
    """Les 4 modes de layout sont accessibles."""
    assert LayoutMode.CAMERA_FULL == 1
    assert LayoutMode.CAMERA_CORNER == 2
    assert LayoutMode.CONTENT_FULL == 3
    assert LayoutMode.SPLIT_50_50 == 4
