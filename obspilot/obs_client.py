"""Wrapper OBS WebSocket avec signaux Qt."""

import base64
import logging

import obsws_python as obs
from PySide6.QtCore import QObject, QTimer, Signal

logger = logging.getLogger("obspilot")

_RECONNECT_INTERVAL_MS = 5000


class OBSClient(QObject):
    """Client OBS WebSocket avec signaux Qt pour les mises à jour UI."""

    connected = Signal()
    disconnected = Signal()
    error = Signal(str)
    screenshot_ready = Signal(bytes)  # PNG bytes

    def __init__(self, parent=None):
        super().__init__(parent)
        self._client: obs.ReqClient | None = None
        self._last_params: tuple[str, int, str] | None = None

        self._reconnect_timer = QTimer(self)
        self._reconnect_timer.setInterval(_RECONNECT_INTERVAL_MS)
        self._reconnect_timer.timeout.connect(self._attempt_reconnect)

    @property
    def is_connected(self) -> bool:
        return self._client is not None

    @property
    def auto_reconnect_active(self) -> bool:
        """True si le timer de reconnexion est en cours."""
        return self._reconnect_timer.isActive()

    def connect(self, host: str, port: int, password: str):
        """Connexion au serveur OBS WebSocket."""
        self._stop_reconnect()
        try:
            self._client = obs.ReqClient(host=host, port=port, password=password)
            self._last_params = (host, port, password)
            logger.info("Connecté à OBS %s:%s", host, port)
            self.connected.emit()
        except Exception as e:
            self._client = None
            logger.error("Connexion OBS échouée %s:%s — %s", host, port, e)
            self.error.emit(str(e))

    def disconnect(self):
        """Déconnexion volontaire du serveur OBS."""
        self._stop_reconnect()
        self._last_params = None
        if self._client:
            try:
                self._client.base_client.ws.close()
            except Exception:
                logger.debug("Erreur lors de la fermeture WebSocket", exc_info=True)
            self._client = None
            self.disconnected.emit()

    # -- Reconnexion automatique --------------------------------------------

    def _handle_connection_lost(self):
        """Appelé quand la connexion est perdue involontairement."""
        if self._client is None:
            return
        self._client = None
        logger.warning("Connexion OBS perdue")
        self.disconnected.emit()
        self._start_reconnect()

    def _start_reconnect(self):
        if self._last_params and not self._reconnect_timer.isActive():
            logger.info("Reconnexion automatique activée (toutes les %ds)",
                        _RECONNECT_INTERVAL_MS // 1000)
            self._reconnect_timer.start()

    def _stop_reconnect(self):
        if self._reconnect_timer.isActive():
            self._reconnect_timer.stop()
            logger.debug("Reconnexion automatique arrêtée")

    def _attempt_reconnect(self):
        """Tentative silencieuse de reconnexion."""
        if self._last_params is None:
            self._stop_reconnect()
            return
        host, port, password = self._last_params
        try:
            self._client = obs.ReqClient(host=host, port=port, password=password)
            self._stop_reconnect()
            logger.info("Reconnecté à OBS %s:%s", host, port)
            self.connected.emit()
        except Exception:
            logger.debug("Tentative de reconnexion échouée")

    @staticmethod
    def _is_connection_error(exc: Exception) -> bool:
        """Heuristique simple pour détecter une perte de connexion."""
        if isinstance(exc, (ConnectionError, OSError, BrokenPipeError)):
            return True
        name = type(exc).__name__
        return "WebSocket" in name or "Connection" in name

    # -- Enregistrement -----------------------------------------------------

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
            except Exception as e:
                if self._is_connection_error(e):
                    self._handle_connection_lost()
                else:
                    logger.warning("Impossible de récupérer le statut d'enregistrement",
                                   exc_info=True)
                return None
        return None

    # -- Screenshots --------------------------------------------------------

    def get_screenshot(self, source_name: str, width: int = 0, height: int = 0) -> bytes | None:
        """Récupère un screenshot PNG d'une source OBS (synchrone).

        Retourne les bytes PNG ou None en cas d'erreur.
        Thread-safe : n'émet aucun signal.
        """
        if not self._client:
            return None
        try:
            resp = self._client.get_source_screenshot(
                name=source_name,
                img_format="png",
                width=width,
                height=height,
                quality=-1,
            )
            img_data = resp.image_data
            if img_data.startswith("data:"):
                img_data = img_data.split(",", 1)[1]
            return base64.b64decode(img_data)
        except Exception:
            logger.debug("Échec screenshot source=%s", source_name, exc_info=True)
            return None

    def request_screenshot(self, source_name: str, width: int = 0, height: int = 0):
        """Demande un screenshot d'une source OBS. Émet screenshot_ready avec les bytes PNG."""
        png_bytes = self.get_screenshot(source_name, width, height)
        if png_bytes is not None:
            self.screenshot_ready.emit(png_bytes)

    # -- Scènes -------------------------------------------------------------

    def get_scene_list(self) -> list[str]:
        if self._client:
            try:
                resp = self._client.get_scene_list()
                return [s["sceneName"] for s in resp.scenes]
            except Exception as e:
                if self._is_connection_error(e):
                    self._handle_connection_lost()
                else:
                    logger.warning("Impossible de récupérer la liste des scènes",
                                   exc_info=True)
                return []
        return []

    def get_input_list(self, kind: str | None = None) -> list[str]:
        """Retourne les noms des inputs OBS, filtré par kind si fourni.

        Exemples de kind : 'dshow_input' (webcam Windows),
        'v4l2_input' (webcam Linux), 'display_capture', etc.
        Si kind est None, retourne tous les inputs.
        """
        if self._client:
            try:
                resp = self._client.get_input_list(kind)
                return [inp["inputName"] for inp in resp.inputs]
            except Exception as e:
                if self._is_connection_error(e):
                    self._handle_connection_lost()
                else:
                    logger.warning("Impossible de récupérer la liste des inputs",
                                   exc_info=True)
                return []
        return []

    def get_current_scene(self) -> str | None:
        if self._client:
            try:
                resp = self._client.get_current_program_scene()
                return resp.scene_name
            except Exception as e:
                if self._is_connection_error(e):
                    self._handle_connection_lost()
                else:
                    logger.warning("Impossible de récupérer la scène courante",
                                   exc_info=True)
                return None
        return None
