"""Widget preview caméra via screenshots OBS."""

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel

from obspilot.obs_client import OBSClient


class ScreenshotWorker(QThread):
    """Thread qui demande un screenshot à OBS via l'API publique."""

    screenshot_fetched = Signal(bytes)

    def __init__(self, obs_client: OBSClient, source_name: str,
                 width: int = 640, height: int = 360, parent=None):
        super().__init__(parent)
        self._obs_client = obs_client
        self._source_name = source_name
        self._width = width
        self._height = height

    def run(self):
        png_bytes = self._obs_client.get_screenshot(
            self._source_name, self._width, self._height,
        )
        if png_bytes:
            self.screenshot_fetched.emit(png_bytes)


class CameraWidget(QLabel):
    """Affiche une preview caméra rafraîchie périodiquement."""

    def __init__(self, obs_client: OBSClient, source_name: str = "", parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background-color: #111;")
        self.setText("Caméra")
        self.setMinimumSize(160, 90)

        self._obs_client = obs_client
        self._source_name = source_name
        self._worker: ScreenshotWorker | None = None
        self._timer_id: int | None = None
        self._last_pixmap: QPixmap | None = None

    @property
    def source_name(self) -> str:
        return self._source_name

    @source_name.setter
    def source_name(self, value: str):
        self._source_name = value

    def start_polling(self, interval_ms: int = 500):
        self.stop_polling()
        self._timer_id = self.startTimer(interval_ms)

    def stop_polling(self):
        if self._timer_id is not None:
            self.killTimer(self._timer_id)
            self._timer_id = None

    def timerEvent(self, event):
        if not self._source_name or not self._obs_client.is_connected:
            return
        if self._worker and self._worker.isRunning():
            return
        self._worker = ScreenshotWorker(self._obs_client, self._source_name, parent=self)
        self._worker.screenshot_fetched.connect(self._on_screenshot)
        self._worker.start()

    def _on_screenshot(self, png_bytes: bytes):
        img = QImage.fromData(png_bytes, "PNG")
        if img.isNull():
            return
        self._last_pixmap = QPixmap.fromImage(img)
        self._apply_scaled_pixmap()

    def _apply_scaled_pixmap(self):
        """Affiche le dernier pixmap mis à l'échelle du widget."""
        if self._last_pixmap is None or self._last_pixmap.isNull():
            return
        scaled = self._last_pixmap.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.setPixmap(scaled)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_scaled_pixmap()
