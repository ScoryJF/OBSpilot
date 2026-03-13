"""Tests pour la sélection de sources OBS (SourcePanel dans ControlWindow)."""

from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import QObject, Signal

from obspilot.controls.main_window import ControlWindow
from obspilot.models.session import Session
from obspilot.models.slide_deck import SlideDeck
from obspilot.services.setup_config import SetupConfig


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
        self.slide_widget = None
        self.browser_widget = None

    def close(self): pass


@pytest.fixture
def obs_client(qapp):
    return FakeOBSClient()


@pytest.fixture
def camera_widget():
    cam = MagicMock()
    cam.source_name = ""
    return cam


@pytest.fixture
def setup_config(tmp_path):
    return SetupConfig()


@pytest.fixture
def control(obs_client, camera_widget, setup_config, qapp):
    session = Session()
    slide_deck = SlideDeck()
    pres = FakePresentationWindow()
    win = ControlWindow(
        session=session,
        obs_client=obs_client,
        slide_deck=slide_deck,
        presentation_window=pres,
        camera_widget=camera_widget,
        setup_config=setup_config,
    )
    return win


class TestSourcePanel:

    def test_panel_exists(self, control):
        """Le panneau de sources existe dans ControlWindow."""
        assert control._source_panel is not None

    def test_combos_have_default(self, control):
        """Les combos ont l'option par défaut."""
        panel = control._source_panel
        assert panel._main_combo.count() == 1
        assert panel._camera_combo.count() == 1
        assert panel._top_right_combo.count() == 1
        assert panel._main_combo.currentData() == ""

    def test_refresh_populates_all_combos(self, control, obs_client):
        """Le rafraîchissement remplit les 3 combos."""
        obs_client._connected = True
        obs_client._inputs = ["Webcam HD", "Capture écran", "NDI Source"]
        control._source_panel.refresh()

        panel = control._source_panel
        assert panel._main_combo.count() == 4  # "Aucune" + 3 sources
        assert panel._camera_combo.count() == 4
        assert panel._top_right_combo.count() == 4

    def test_refresh_clears_when_disconnected(self, control, obs_client):
        """Le rafraîchissement vide les combos si déconnecté."""
        obs_client._connected = True
        obs_client._inputs = ["Webcam"]
        control._source_panel.refresh()
        assert control._source_panel._camera_combo.count() == 2

        obs_client._connected = False
        control._source_panel.refresh()
        assert control._source_panel._camera_combo.count() == 1

    def test_camera_selection_updates_widget(self, control, obs_client):
        """Changer la caméra met à jour le CameraWidget."""
        obs_client._connected = True
        obs_client._inputs = ["Webcam HD", "Écran"]
        control._source_panel.refresh()

        control._source_panel._camera_combo.setCurrentIndex(1)  # "Webcam HD"

        assert control._camera_widget.source_name == "Webcam HD"

    def test_selection_none_sets_empty(self, control, obs_client):
        """Sélectionner 'Aucune' vide le source_name."""
        obs_client._connected = True
        obs_client._inputs = ["Webcam"]
        control._source_panel.refresh()

        control._source_panel._camera_combo.setCurrentIndex(1)
        control._source_panel._camera_combo.setCurrentIndex(0)

        assert control._camera_widget.source_name == ""

    def test_refresh_preserves_selection(self, control, obs_client, setup_config):
        """Le rafraîchissement conserve la sélection via config."""
        obs_client._connected = True
        obs_client._inputs = ["Webcam", "Écran"]
        setup_config.camera_source = "Écran"
        control._source_panel.refresh()

        assert control._source_panel._camera_combo.currentData() == "Écran"

    def test_refresh_resets_if_source_gone(self, control, obs_client, setup_config):
        """Le rafraîchissement reset si la source n'existe plus."""
        obs_client._connected = True
        obs_client._inputs = ["Webcam", "Écran"]
        setup_config.camera_source = "Écran"
        control._source_panel.refresh()

        obs_client._inputs = ["Webcam"]
        control._source_panel.refresh()
        assert control._source_panel._camera_combo.currentData() == ""

    def test_connected_signal_refreshes(self, control, obs_client):
        """Le signal connected rafraîchit les sources."""
        obs_client._connected = True
        obs_client._inputs = ["Webcam Live"]
        obs_client.connected.emit()

        assert control._source_panel._camera_combo.count() == 2
        assert control._source_panel._camera_combo.itemText(1) == "Webcam Live"

    def test_sources_changed_signal_emitted(self, control, obs_client):
        """Le signal sources_changed est émis quand on change une source."""
        obs_client._connected = True
        obs_client._inputs = ["Webcam"]
        control._source_panel.refresh()

        received = []
        control._source_panel.sources_changed.connect(lambda: received.append(True))
        control._source_panel._camera_combo.setCurrentIndex(1)

        assert len(received) == 1

    def test_main_source_selection(self, control, obs_client):
        """Sélectionner une source principale fonctionne."""
        obs_client._connected = True
        obs_client._inputs = ["Présentation", "Webcam"]
        control._source_panel.refresh()

        control._source_panel._main_combo.setCurrentIndex(1)

        assert control._source_panel.main_source == "Présentation"

    def test_top_right_optional(self, control, obs_client):
        """La source overlay reste vide par défaut."""
        obs_client._connected = True
        obs_client._inputs = ["Source1"]
        control._source_panel.refresh()

        assert control._source_panel.top_right_source == ""
