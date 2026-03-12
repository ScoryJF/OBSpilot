"""Widget preview caméra via screenshots OBS."""

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel

from obspilot.obs_client import OBSClient


class ScreenshotWorker(QThread):
    """Thread qui demande un screenshot à OBS."""

    screenshot_fetched = Signal(bytes)

    def __init__(self, obs_client: OBSClient, source_name: str, parent=None):
        super().__init__(parent)
        self._obs_client = obs_client
        self._source_name = source_name

    def run(self):
        if not self._obs_client.is_connected:
            return
        try:
            import base64

            resp = self._obs_client._client.get_source_screenshot(
                name=self._source_name,
                img_format="png",
                width=640,
                height=360,
            )
            img_data = resp.image_data
            if img_data.startswith("data:"):
                img_data = img_data.split(",", 1)[1]
            png_bytes = base64.b64decode(img_data)
            self.screenshot_fetched.emit(png_bytes)
        except Exception:
            pass


class CameraWidget(QLabel):
    """Affiche une preview caméra rafraîchie toutes les 500ms."""

    def __init__(self, obs_client: OBSClient, source_name: str = "", parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background-color: #111;")
        self.setText("Caméra")

        self._obs_client = obs_client
        self._source_name = source_name
        self._worker: ScreenshotWorker | None = None
        self._timer_id: int | None = None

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
        self._worker = ScreenshotWorker(self._obs_client, self._source_name, self)
        self._worker.screenshot_fetched.connect(self._on_screenshot)
        self._worker.start()

    def _on_screenshot(self, png_bytes: bytes):
        img = QImage.fromData(png_bytes, "PNG")
        if img.isNull():
            return
        pixmap = QPixmap.fromImage(img)
        scaled = pixmap.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.setPixmap(scaled)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        pix = self.pixmap()
        if pix and not pix.isNull():
            self._on_screenshot(b"")  # no-op: QImage will be null
