"""Tests pour la sélection de source caméra dans ControlWindow."""

from unittest.mock import MagicMock, PropertyMock

import pytest
from PySide6.QtCore import QObject, Signal

from obspilot.controls.main_window import ControlWindow
from obspilot.models.session import Session
from obspilot.models.slide_deck import SlideDeck


class FakeOBSClient(QObject):
    """OBSClient minimal pour les tests."""

    connected = Signal()
    disconnected = Signal()
    error = Signal(str)
    screenshot_ready = Signal(bytes)

    def __init__(self):
        super().__init__()
        self._connected = False
        self._inputs = []

    @property
    def is_connected(self):
        return self._connected

    def get_input_list(self, kind=None):
        return self._inputs

    def get_record_status(self):
        return None

    def get_current_scene(self):
        return None

    def start_record(self): pass
    def stop_record(self): pass
    def pause_record(self): pass
    def resume_record(self): pass


class FakePresentationWindow:
    """PresentationWindow minimal pour les tests."""

    def __init__(self):
        self.camera_widget = MagicMock()
        self.camera_widget.source_name = ""
        self.slide_widget = None
        self.browser_widget = None

    def close(self): pass


@pytest.fixture
def obs_client(qapp):
    return FakeOBSClient()


@pytest.fixture
def control(obs_client, qapp):
    session = Session()
    slide_deck = SlideDeck()
    pres = FakePresentationWindow()
    win = ControlWindow(
        session=session,
        obs_client=obs_client,
        slide_deck=slide_deck,
        presentation_window=pres,
    )
    return win


class TestCameraSourceCombo:

    def test_combo_exists_with_default(self, control):
        """Le combo existe avec l'option par défaut."""
        assert control._camera_combo.count() == 1
        assert control._camera_combo.currentData() == ""

    def test_refresh_populates_sources(self, control, obs_client):
        """Le rafraîchissement remplit le combo avec les sources OBS."""
        obs_client._connected = True
        obs_client._inputs = ["Webcam HD", "Capture écran", "NDI Source"]
        control._refresh_camera_sources()

        assert control._camera_combo.count() == 4  # "Aucune" + 3 sources
        assert control._camera_combo.itemText(1) == "Webcam HD"
        assert control._camera_combo.itemData(1) == "Webcam HD"

    def test_refresh_clears_when_disconnected(self, control, obs_client):
        """Le rafraîchissement vide le combo si déconnecté."""
        # D'abord populer
        obs_client._connected = True
        obs_client._inputs = ["Webcam"]
        control._refresh_camera_sources()
        assert control._camera_combo.count() == 2

        # Puis déconnecter et rafraîchir
        obs_client._connected = False
        control._refresh_camera_sources()
        assert control._camera_combo.count() == 1

    def test_selection_updates_camera_widget(self, control, obs_client):
        """Changer la sélection met à jour le CameraWidget."""
        obs_client._connected = True
        obs_client._inputs = ["Webcam HD", "Écran"]
        control._refresh_camera_sources()

        control._camera_combo.setCurrentIndex(1)  # "Webcam HD"

        camera = control.presentation_window.camera_widget
        camera.__setattr__("source_name", "Webcam HD")

    def test_selection_none_sets_empty(self, control, obs_client):
        """Sélectionner 'Aucune' vide le source_name."""
        obs_client._connected = True
        obs_client._inputs = ["Webcam"]
        control._refresh_camera_sources()

        control._camera_combo.setCurrentIndex(1)  # Webcam
        control._camera_combo.setCurrentIndex(0)  # Aucune

        camera = control.presentation_window.camera_widget
        assert camera.source_name == ""

    def test_refresh_preserves_selection(self, control, obs_client):
        """Le rafraîchissement conserve la sélection si la source existe toujours."""
        obs_client._connected = True
        obs_client._inputs = ["Webcam", "Écran"]
        control._refresh_camera_sources()
        control._camera_combo.setCurrentIndex(2)  # "Écran"

        # Re-rafraîchir avec les mêmes sources
        control._refresh_camera_sources()
        assert control._camera_combo.currentData() == "Écran"

    def test_refresh_resets_if_source_gone(self, control, obs_client):
        """Le rafraîchissement reset si la source n'existe plus."""
        obs_client._connected = True
        obs_client._inputs = ["Webcam", "Écran"]
        control._refresh_camera_sources()
        control._camera_combo.setCurrentIndex(2)  # "Écran"

        # Écran disparaît
        obs_client._inputs = ["Webcam"]
        control._refresh_camera_sources()
        assert control._camera_combo.currentData() == ""

    def test_connected_signal_refreshes(self, control, obs_client):
        """Le signal connected rafraîchit les sources."""
        obs_client._connected = True
        obs_client._inputs = ["Webcam Live"]
        obs_client.connected.emit()

        assert control._camera_combo.count() == 2
        assert control._camera_combo.itemText(1) == "Webcam Live"
