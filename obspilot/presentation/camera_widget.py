"""Widget preview caméra via screenshots OBS."""

import logging
import time

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel

from obspilot.obs_client import OBSClient

logger = logging.getLogger("obspilot.camera")

# Paramètres preview optimisés pour la fluidité
_PREVIEW_WIDTH = 480
_PREVIEW_HEIGHT = 270
_PREVIEW_FORMAT = "jpeg"
_PREVIEW_QUALITY = 70
_MIN_FRAME_DELAY_MS = 16  # ~60fps cap (évite spin à 100% CPU)
_RETRY_DELAY_MS = 500  # Délai avant retry après erreur


class ScreenshotWorker(QThread):
    """Thread qui demande un screenshot à OBS via l'API publique."""

    screenshot_fetched = Signal(bytes)
    screenshot_failed = Signal(str)

    def __init__(self, obs_client: OBSClient, source_name: str,
                 width: int = _PREVIEW_WIDTH, height: int = _PREVIEW_HEIGHT,
                 img_format: str = _PREVIEW_FORMAT,
                 img_quality: int = _PREVIEW_QUALITY,
                 parent=None):
        super().__init__(parent)
        self._obs_client = obs_client
        self._source_name = source_name
        self._width = width
        self._height = height
        self._img_format = img_format
        self._img_quality = img_quality

    def run(self):
        self._start_time = time.monotonic()
        png_bytes = self._obs_client.get_screenshot(
            self._source_name, self._width, self._height,
            img_format=self._img_format, img_quality=self._img_quality,
        )
        self.elapsed_ms = (time.monotonic() - self._start_time) * 1000
        if png_bytes:
            self.screenshot_fetched.emit(png_bytes)
        else:
            msg = self._obs_client._last_screenshot_error or "Capture impossible"
            self.screenshot_failed.emit(msg)


class CameraWidget(QLabel):
    """Affiche une preview caméra rafraîchie en continu (chaînage de frames)."""

    def __init__(self, obs_client: OBSClient, source_name: str = "", parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background-color: #111;")
        self.setText("Caméra")
        self.setMinimumSize(160, 90)

        self._obs_client = obs_client
        self._source_name = source_name
        self._worker: ScreenshotWorker | None = None
        self._last_pixmap: QPixmap | None = None
        self._in_error: bool = False
        self._polling_active: bool = False

        # Instrumentation (DEBUG uniquement)
        self._frame_count: int = 0
        self._latency_sum: float = 0.0
        self._stats_last_log: float = 0.0
        self._stats_interval: float = 5.0  # Log toutes les 5 secondes

        # Écoute les changements de connexion OBS pour arrêter/reprendre le polling
        self._obs_client.disconnected.connect(self._on_obs_disconnected)
        self._obs_client.connected.connect(self._on_obs_reconnected)

    @property
    def source_name(self) -> str:
        return self._source_name

    @source_name.setter
    def source_name(self, value: str):
        self._source_name = value

    def start_polling(self, interval_ms: int = 100):
        """Démarre la capture continue. interval_ms est le délai de retry en cas d'erreur."""
        self._polling_active = True
        self._request_next_frame()

    def stop_polling(self):
        self._polling_active = False

    def _on_obs_disconnected(self):
        """OBS déconnecté — le polling s'arrête naturellement (pas de spin inutile)."""
        if self._polling_active:
            logger.debug("Preview caméra: polling suspendu (OBS déconnecté)")

    def _on_obs_reconnected(self):
        """OBS reconnecté — reprend le polling s'il était actif."""
        if self._polling_active:
            logger.debug("Preview caméra: reprise du polling après reconnexion")
            self._in_error = False
            self._request_next_frame()

    def _request_next_frame(self):
        """Lance la capture suivante si le polling est actif."""
        if not self._polling_active:
            return
        if not self._obs_client.is_connected:
            # OBS déconnecté — le signal connected relancera le polling.
            return
        if not self._source_name:
            # Source pas encore assignée (auto-détection en cours) — retry court.
            QTimer.singleShot(_RETRY_DELAY_MS, self._request_next_frame)
            return
        if self._worker and self._worker.isRunning():
            return
        self._worker = ScreenshotWorker(self._obs_client, self._source_name, parent=self)
        self._worker.screenshot_fetched.connect(self._on_screenshot)
        self._worker.screenshot_failed.connect(self._on_screenshot_error)
        self._worker.finished.connect(self._on_worker_finished)
        self._worker.start()

    def _on_worker_finished(self):
        """Chaîne la frame suivante dès que la précédente est terminée."""
        if self._worker and hasattr(self._worker, "elapsed_ms"):
            self._frame_count += 1
            self._latency_sum += self._worker.elapsed_ms
            self._log_stats_if_due()
        if self._polling_active:
            delay = _RETRY_DELAY_MS if self._in_error else _MIN_FRAME_DELAY_MS
            QTimer.singleShot(delay, self._request_next_frame)

    def _log_stats_if_due(self):
        """Logue les stats de capture toutes les _stats_interval secondes."""
        now = time.monotonic()
        if now - self._stats_last_log < self._stats_interval:
            return
        if self._frame_count == 0:
            return
        elapsed = now - self._stats_last_log if self._stats_last_log else self._stats_interval
        fps = self._frame_count / elapsed if elapsed > 0 else 0
        avg_latency = self._latency_sum / self._frame_count
        logger.debug(
            "Preview caméra: %.1f fps, latence moy. %.0f ms (%d frames)",
            fps, avg_latency, self._frame_count,
        )
        self._frame_count = 0
        self._latency_sum = 0.0
        self._stats_last_log = now

    def _on_screenshot(self, data: bytes):
        img = QImage.fromData(data)
        if img.isNull():
            return
        if self._in_error:
            self._in_error = False
            self.setStyleSheet("background-color: #111;")
        self._last_pixmap = QPixmap.fromImage(img)
        self._apply_scaled_pixmap()

    def _on_screenshot_error(self, message: str):
        if not self._in_error or self.text() != message:
            self._in_error = True
            self.clear()
            self.setText(message)
            self.setStyleSheet("background-color: #111; color: #e57373;")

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
