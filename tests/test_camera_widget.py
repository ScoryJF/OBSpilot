"""Tests pour obspilot.presentation.camera_widget."""

from unittest.mock import MagicMock, patch

import pytest
from PySide6.QtCore import QSize

from obspilot.presentation.camera_widget import CameraWidget, ScreenshotWorker


@pytest.fixture
def obs_client(qapp):
    """OBSClient mocké."""
    client = MagicMock()
    client.is_connected = True
    return client


@pytest.fixture
def widget(obs_client, qapp):
    w = CameraWidget(obs_client, source_name="Cam1")
    w.resize(320, 180)
    return w


# --- ScreenshotWorker ------------------------------------------------------

class TestScreenshotWorker:

    def test_calls_get_screenshot(self, obs_client, qapp):
        obs_client.get_screenshot.return_value = b"fake_png"
        worker = ScreenshotWorker(obs_client, "Cam1", 640, 360)
        worker.run()
        obs_client.get_screenshot.assert_called_once_with("Cam1", 640, 360)

    def test_emits_on_success(self, obs_client, qapp, qtbot):
        obs_client.get_screenshot.return_value = b"fake_png"
        worker = ScreenshotWorker(obs_client, "Cam1")
        with qtbot.waitSignal(worker.screenshot_fetched, timeout=1000):
            worker.start()

    def test_no_emit_on_none(self, obs_client, qapp):
        obs_client.get_screenshot.return_value = None
        worker = ScreenshotWorker(obs_client, "Cam1")
        received = []
        worker.screenshot_fetched.connect(received.append)
        worker.run()
        assert received == []

    def test_no_emit_on_empty(self, obs_client, qapp):
        obs_client.get_screenshot.return_value = b""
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
        assert widget._timer_id is None

    def test_source_name_setter(self, widget):
        widget.source_name = "Cam2"
        assert widget.source_name == "Cam2"

    def test_start_stop_polling(self, widget):
        widget.start_polling(1000)
        assert widget._timer_id is not None

        widget.stop_polling()
        assert widget._timer_id is None

    def test_start_polling_replaces_previous(self, widget):
        widget.start_polling(1000)
        first_id = widget._timer_id
        widget.start_polling(500)
        assert widget._timer_id is not None
        assert widget._timer_id != first_id

    def test_timer_skips_when_no_source(self, widget, obs_client):
        widget.source_name = ""
        widget.timerEvent(None)
        assert widget._worker is None

    def test_timer_skips_when_disconnected(self, widget, obs_client):
        obs_client.is_connected = False
        widget.timerEvent(None)
        assert widget._worker is None

    def test_on_screenshot_stores_pixmap(self, widget):
        """Un PNG valide 1x1 rouge met à jour le pixmap."""
        # PNG 1x1 rouge minimal
        import base64
        png_b64 = (
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4"
            "nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC"
        )
        png_bytes = base64.b64decode(png_b64)
        widget._on_screenshot(png_bytes)
        assert widget._last_pixmap is not None
        assert not widget._last_pixmap.isNull()

    def test_on_screenshot_invalid_png(self, widget):
        """Des bytes invalides ne plantent pas et ne mettent pas à jour."""
        widget._on_screenshot(b"not a png")
        assert widget._last_pixmap is None

    def test_resize_rescales(self, widget):
        """resizeEvent re-scale le pixmap stocké."""
        import base64
        png_b64 = (
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4"
            "nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC"
        )
        widget._on_screenshot(base64.b64decode(png_b64))
        # Simuler un resize
        widget.resize(640, 360)
        pix = widget.pixmap()
        assert pix is not None
        assert not pix.isNull()
