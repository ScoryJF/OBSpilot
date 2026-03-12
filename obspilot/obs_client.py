"""Wrapper OBS WebSocket avec signaux Qt."""

import base64
import logging

import obsws_python as obs
from PySide6.QtCore import QObject, Signal

logger = logging.getLogger("obspilot")


class OBSClient(QObject):
    """Client OBS WebSocket avec signaux Qt pour les mises à jour UI."""

    connected = Signal()
    disconnected = Signal()
    error = Signal(str)
    screenshot_ready = Signal(bytes)  # PNG bytes

    def __init__(self, parent=None):
        super().__init__(parent)
        self._client: obs.ReqClient | None = None

    @property
    def is_connected(self) -> bool:
        return self._client is not None

    def connect(self, host: str, port: int, password: str):
        """Connexion au serveur OBS WebSocket."""
        try:
            self._client = obs.ReqClient(host=host, port=port, password=password)
            logger.info("Connecté à OBS %s:%s", host, port)
            self.connected.emit()
        except Exception as e:
            self._client = None
            logger.error("Connexion OBS échouée %s:%s — %s", host, port, e)
            self.error.emit(str(e))

    def disconnect(self):
        """Déconnexion du serveur OBS."""
        if self._client:
            try:
                self._client.base_client.ws.close()
            except Exception:
                logger.debug("Erreur lors de la fermeture WebSocket", exc_info=True)
            self._client = None
            self.disconnected.emit()

    def start_record(self):
        if self._client:
            try:
                self._client.start_record()
            except Exception as e:
                self.error.emit(str(e))

    def pause_record(self):
        if self._client:
            try:
                self._client.pause_record()
            except Exception as e:
                self.error.emit(str(e))

    def resume_record(self):
        if self._client:
            try:
                self._client.resume_record()
            except Exception as e:
                self.error.emit(str(e))

    def toggle_record_pause(self):
        if self._client:
            try:
                self._client.toggle_record_pause()
            except Exception as e:
                self.error.emit(str(e))

    def stop_record(self):
        if self._client:
            try:
                self._client.stop_record()
            except Exception as e:
                self.error.emit(str(e))

    def get_record_status(self) -> dict | None:
        if self._client:
            try:
                status = self._client.get_record_status()
                return {
                    "active": status.output_active,
                    "paused": status.output_paused,
                    "timecode": getattr(status, "output_timecode", "00:00:00"),
                }
            except Exception:
                logger.warning("Impossible de récupérer le statut d'enregistrement", exc_info=True)
                return None
        return None

    def request_screenshot(self, source_name: str, width: int = 0, height: int = 0):
        """Demande un screenshot d'une source OBS. Émet screenshot_ready avec les bytes PNG."""
        if not self._client:
            return
        try:
            resp = self._client.get_source_screenshot(
                name=source_name,
                img_format="png",
                width=width,
                height=height,
            )
            img_data = resp.image_data
            if img_data.startswith("data:"):
                img_data = img_data.split(",", 1)[1]
            png_bytes = base64.b64decode(img_data)
            self.screenshot_ready.emit(png_bytes)
        except Exception:
            logger.debug("Échec screenshot source=%s", source_name, exc_info=True)

    def get_scene_list(self) -> list[str]:
        if self._client:
            try:
                resp = self._client.get_scene_list()
                return [s["sceneName"] for s in resp.scenes]
            except Exception:
                logger.warning("Impossible de récupérer la liste des scènes", exc_info=True)
                return []
        return []

    def get_current_scene(self) -> str | None:
        if self._client:
            try:
                resp = self._client.get_current_program_scene()
                return resp.scene_name
            except Exception:
                logger.warning("Impossible de récupérer la scène courante", exc_info=True)
                return None
        return None
