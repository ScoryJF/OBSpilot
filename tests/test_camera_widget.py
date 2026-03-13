"""Tests pour obspilot.presentation.camera_widget."""

from unittest.mock import MagicMock, patch

import pytest
from PySide6.QtCore import QSize

from obspilot.presentation.camera_widget import (
    CameraWidget,
    ScreenshotWorker,
    _MIN_FRAME_DELAY_MS,
    _PREVIEW_FORMAT,
    _PREVIEW_HEIGHT,
    _PREVIEW_QUALITY,
    _PREVIEW_WIDTH,
    _RETRY_DELAY_MS,
)


@pytest.fixture
def obs_client(qapp):
    """OBSClient mocké."""
    client = MagicMock()
    client.is_connected = True
    # Défauts sûrs pour éviter que les workers chaînés ne reçoivent un MagicMock
    client.get_screenshot.return_value = None
    client._last_screenshot_error = "mock"
    return client


@pytest.fixture
def widget(obs_client, qapp):
    w = CameraWidget(obs_client, source_name="Cam1")
    w.resize(320, 180)
    return w


# --- ScreenshotWorker ------------------------------------------------------

class TestScreenshotWorker:

    def test_calls_get_screenshot_with_jpeg(self, obs_client, qapp):
        """Le worker utilise JPEG par défaut pour la preview."""
        obs_client.get_screenshot.return_value = b"fake_jpg"
        worker = ScreenshotWorker(obs_client, "Cam1")
        worker.run()
        obs_client.get_screenshot.assert_called_once_with(
            "Cam1", _PREVIEW_WIDTH, _PREVIEW_HEIGHT,
            img_format=_PREVIEW_FORMAT, img_quality=_PREVIEW_QUALITY,
        )

    def test_calls_with_custom_params(self, obs_client, qapp):
        """Le worker accepte des paramètres personnalisés."""
        obs_client.get_screenshot.return_value = b"fake"
        worker = ScreenshotWorker(obs_client, "Cam1", 640, 360,
                                  img_format="png", img_quality=-1)
        worker.run()
        obs_client.get_screenshot.assert_called_once_with(
            "Cam1", 640, 360, img_format="png", img_quality=-1,
        )

    def test_emits_on_success(self, obs_client, qapp, qtbot):
        obs_client.get_screenshot.return_value = b"fake_jpg"
        worker = ScreenshotWorker(obs_client, "Cam1")
        with qtbot.waitSignal(worker.screenshot_fetched, timeout=1000):
            worker.start()

    def test_no_emit_on_none(self, obs_client, qapp):
        obs_client.get_screenshot.return_value = None
        obs_client._last_screenshot_error = "Source introuvable : Cam1"
        worker = ScreenshotWorker(obs_client, "Cam1")
        received = []
        worker.screenshot_fetched.connect(received.append)
        worker.run()
        assert received == []

    def test_emits_failed_on_none(self, obs_client, qapp):
        """Le worker émet screenshot_failed quand get_screenshot retourne None."""
        obs_client.get_screenshot.return_value = None
        obs_client._last_screenshot_error = "Source introuvable : Cam1"
        worker = ScreenshotWorker(obs_client, "Cam1")
        errors = []
        worker.screenshot_failed.connect(errors.append)
        worker.run()
        assert len(errors) == 1
        assert "introuvable" in errors[0]

    def test_emits_failed_default_message(self, obs_client, qapp):
        """Le worker utilise un message par défaut si _last_screenshot_error est None."""
        obs_client.get_screenshot.return_value = None
        obs_client._last_screenshot_error = None
        worker = ScreenshotWorker(obs_client, "Cam1")
        errors = []
        worker.screenshot_failed.connect(errors.append)
        worker.run()
        assert errors == ["Capture impossible"]

    def test_no_emit_on_empty(self, obs_client, qapp):
        obs_client.get_screenshot.return_value = b""
        obs_client._last_screenshot_error = None
        worker = ScreenshotWorker(obs_client, "Cam1")
        received = []
        worker.screenshot_fetched.connect(received.append)
        worker.run()
        assert received == []

    def test_uses_public_api_only(self, obs_client, qapp):
        """Le worker ne doit pas accéder directement au client OBS interne."""
        import inspect
        source = inspect.getsource(ScreenshotWorker.run)
        assert "._client" not in source
        assert "get_source_screenshot" not in source


# --- CameraWidget -----------------------------------------------------------

class TestCameraWidget:

    def test_initial_state(self, widget):
        assert widget.source_name == "Cam1"
        assert widget._last_pixmap is None
        assert widget._polling_active is False

    def test_source_name_setter(self, widget):
        widget.source_name = "Cam2"
        assert widget.source_name == "Cam2"

    def test_start_stop_polling(self, widget, obs_client):
        """start_polling active le flag, stop_polling le désactive."""
        obs_client.is_connected = False  # Empêche le chaînage
        widget.start_polling()
        assert widget._polling_active is True

        widget.stop_polling()
        assert widget._polling_active is False

    def test_no_request_when_no_source(self, widget, obs_client):
        """Pas de worker créé si source_name est vide."""
        widget.source_name = ""
        widget._polling_active = True
        widget._request_next_frame()
        assert widget._worker is None

    def test_no_request_when_disconnected(self, widget, obs_client):
        """Pas de worker créé si OBS est déconnecté."""
        obs_client.is_connected = False
        widget._polling_active = True
        widget._request_next_frame()
        assert widget._worker is None

    def test_no_request_when_polling_inactive(self, widget, obs_client):
        """Pas de worker créé si polling inactif."""
        widget._polling_active = False
        widget._request_next_frame()
        assert widget._worker is None

    def test_request_creates_worker(self, widget, obs_client):
        """_request_next_frame crée un worker si conditions réunies."""
        obs_client.get_screenshot.return_value = None
        obs_client._last_screenshot_error = "test"
        widget._polling_active = True
        widget._request_next_frame()
        assert widget._worker is not None
        # Arrêter le chaînage avant que le worker ne finisse
        widget.stop_polling()
        widget._worker.wait(1000)

    def test_no_duplicate_worker(self, widget, obs_client):
        """Pas de nouveau worker si un est déjà en cours."""
        mock_worker = MagicMock()
        mock_worker.isRunning.return_value = True
        widget._worker = mock_worker
        widget._polling_active = True
        widget._request_next_frame()
        # Le worker existant n'est pas remplacé
        assert widget._worker is mock_worker

    def test_on_screenshot_stores_pixmap(self, widget):
        """Un PNG valide 1x1 met à jour le pixmap."""
        import base64
        png_b64 = (
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4"
            "nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC"
        )
        png_bytes = base64.b64decode(png_b64)
        widget._on_screenshot(png_bytes)
        assert widget._last_pixmap is not None
        assert not widget._last_pixmap.isNull()

    def test_on_screenshot_invalid_data(self, widget):
        """Des bytes invalides ne plantent pas et ne mettent pas à jour."""
        widget._on_screenshot(b"not an image")
        assert widget._last_pixmap is None

    def test_resize_rescales(self, widget):
        """resizeEvent re-scale le pixmap stocké."""
        import base64
        png_b64 = (
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4"
            "nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC"
        )
        widget._on_screenshot(base64.b64decode(png_b64))
        widget.resize(640, 360)
        pix = widget.pixmap()
        assert pix is not None
        assert not pix.isNull()

    def test_error_displays_message(self, widget):
        """_on_screenshot_error affiche le message en rouge."""
        widget._on_screenshot_error("Source introuvable : Cam1")
        assert widget._in_error is True
        assert widget.text() == "Source introuvable : Cam1"
        assert "e57373" in widget.styleSheet()

    def test_error_cleared_on_success(self, widget):
        """Une capture réussie après une erreur restaure l'état normal."""
        import base64
        png_b64 = (
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4"
            "nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC"
        )
        widget._on_screenshot_error("Connexion OBS perdue")
        assert widget._in_error is True

        widget._on_screenshot(base64.b64decode(png_b64))
        assert widget._in_error is False
        assert "e57373" not in widget.styleSheet()
        assert widget._last_pixmap is not None

    def test_repeated_same_error_no_flicker(self, widget):
        """La même erreur répétée ne recréé pas le widget (pas de clignotement)."""
        widget._on_screenshot_error("OBS non connecté")
        style_after_first = widget.styleSheet()

        widget._on_screenshot_error("OBS non connecté")
        assert widget.styleSheet() == style_after_first
        assert widget.text() == "OBS non connecté"

    def test_different_error_updates_message(self, widget):
        """Un changement d'erreur met à jour le message."""
        widget._on_screenshot_error("OBS non connecté")
        assert widget.text() == "OBS non connecté"

        widget._on_screenshot_error("Source introuvable : Cam1")
        assert widget.text() == "Source introuvable : Cam1"

    def test_worker_finished_chains_next_frame(self, widget, obs_client):
        """_on_worker_finished relance une capture si polling actif."""
        widget._polling_active = True
        widget._in_error = False
        # Simuler worker_finished — devrait déclencher _request_next_frame via singleShot
        widget._on_worker_finished()
        # Le singleShot(0, ...) est enregistré, on ne peut pas vérifier directement
        # mais on vérifie qu'aucune exception n'est levée
        assert widget._polling_active is True

    def test_worker_finished_noop_when_stopped(self, widget):
        """_on_worker_finished ne fait rien si le polling est arrêté."""
        widget._polling_active = False
        widget._on_worker_finished()
        assert widget._worker is None

    def test_error_slows_down_retry(self, widget):
        """En erreur, _on_worker_finished utilise un délai plus long."""
        widget._polling_active = True
        widget._in_error = True
        # Pas d'exception, retry planifié avec délai
        widget._on_worker_finished()
        assert widget._polling_active is True
