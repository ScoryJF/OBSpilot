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
    _screenshot_connection_lost = Signal()  # thread-safe bridge → main thread

    def __init__(self, parent=None):
        super().__init__(parent)
        self._client: obs.ReqClient | None = None
        self._screenshot_client: obs.ReqClient | None = None
        self._last_params: tuple[str, int, str] | None = None
        self._last_screenshot_error: str | None = None

        self._reconnect_timer = QTimer(self)
        self._reconnect_timer.setInterval(_RECONNECT_INTERVAL_MS)
        self._reconnect_timer.timeout.connect(self._attempt_reconnect)

        # Le worker screenshot tourne dans un QThread — il ne doit jamais appeler
        # _handle_connection_lost directement (QTimer.start interdit hors main thread).
        # Ce signal queued-connection sert de pont thread-safe.
        self._screenshot_connection_lost.connect(self._handle_connection_lost)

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
            # Client dédié screenshots (thread-safe : évite le mélange de réponses)
            try:
                self._screenshot_client = obs.ReqClient(
                    host=host, port=port, password=password,
                )
            except Exception:
                logger.warning("Client screenshot dédié non disponible, fallback partagé")
                self._screenshot_client = None
            logger.info("Connecté à OBS %s:%s", host, port)
            self.connected.emit()
        except Exception as e:
            self._client = None
            self._screenshot_client = None
            logger.error("Connexion OBS échouée %s:%s — %s", host, port, e)
            self.error.emit(str(e))

    def disconnect(self):
        """Déconnexion volontaire du serveur OBS."""
        self._stop_reconnect()
        self._last_params = None
        if self._screenshot_client:
            try:
                self._screenshot_client.base_client.ws.close()
            except Exception:
                logger.debug("Erreur fermeture WebSocket screenshot", exc_info=True)
            self._screenshot_client = None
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
        self._screenshot_client = None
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
            try:
                self._screenshot_client = obs.ReqClient(
                    host=host, port=port, password=password,
                )
            except Exception:
                self._screenshot_client = None
            self._stop_reconnect()
            logger.info("Reconnecté à OBS %s:%s", host, port)
            self.connected.emit()
        except Exception:
            logger.debug("Tentative de reconnexion échouée")

    @staticmethod
    def _is_connection_error(exc: Exception) -> bool:
        """Heuristique simple pour détecter une perte de connexion."""
        import json
        if isinstance(exc, (ConnectionError, OSError, BrokenPipeError)):
            return True
        # WebSocket mort → réponse vide → JSONDecodeError
        if isinstance(exc, json.JSONDecodeError):
            return True
        name = type(exc).__name__
        return "WebSocket" in name or "Connection" in name

    def _set_screenshot_error(self, user_msg: str, log_fmt: str, *log_args):
        """Positionne l'erreur screenshot et logue WARNING (une seule fois par erreur distincte)."""
        if self._last_screenshot_error != user_msg:
            logger.warning(log_fmt, *log_args)
        self._last_screenshot_error = user_msg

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

    def get_screenshot(
        self,
        source_name: str,
        width: int = 0,
        height: int = 0,
        *,
        img_format: str = "png",
        img_quality: int = -1,
    ) -> bytes | None:
        """Récupère un screenshot d'une source OBS (synchrone).

        Args:
            img_format: "png" (lossless) ou "jpeg" (plus rapide pour preview).
            img_quality: Qualité JPEG (1-100), -1 pour défaut.

        Retourne les bytes image ou None en cas d'erreur.
        Thread-safe : utilise un client WebSocket dédié pour éviter le
        mélange de réponses avec les appels du main thread.
        """
        client = self._screenshot_client or self._client
        if not client:
            self._set_screenshot_error("OBS non connecté",
                                       "Screenshot impossible : OBS non connecté")
            return None
        try:
            resp = client.get_source_screenshot(
                name=source_name,
                img_format=img_format,
                width=width,
                height=height,
                quality=img_quality,
            )
            img_data = resp.image_data
            if img_data.startswith("data:"):
                img_data = img_data.split(",", 1)[1]
            self._last_screenshot_error = None
            return base64.b64decode(img_data)
        except Exception as e:
            if self._is_connection_error(e):
                self._set_screenshot_error(
                    "Connexion OBS perdue",
                    "Screenshot impossible : connexion OBS perdue",
                )
                # Pont thread-safe : le worker tourne dans un QThread,
                # _handle_connection_lost doit s'exécuter sur le main thread.
                self._screenshot_connection_lost.emit()
            elif "No source" in str(e) or "not found" in str(e).lower():
                self._set_screenshot_error(
                    f"Source introuvable : {source_name}",
                    "Source OBS introuvable : %s", source_name,
                )
            else:
                self._set_screenshot_error(
                    f"Impossible de capturer la source : {source_name}",
                    "Capture impossible pour source=%s — %s: %s",
                    source_name, type(e).__name__, e,
                )
            return None

    def request_screenshot(self, source_name: str, width: int = 0, height: int = 0):
        """Demande un screenshot d'une source OBS. Émet screenshot_ready ou error."""
        png_bytes = self.get_screenshot(source_name, width, height)
        if png_bytes is not None:
            self.screenshot_ready.emit(png_bytes)
        elif self._last_screenshot_error:
            self.error.emit(self._last_screenshot_error)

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

    def scene_exists(self, scene_name: str) -> bool:
        """Vérifie si une scène existe dans OBS."""
        return scene_name in self.get_scene_list()

    def get_scene_item_list(self, scene_name: str) -> list[dict]:
        """Retourne les items d'une scène avec leurs métadonnées.

        Chaque item contient au minimum 'sceneItemId' et 'sourceName'.
        """
        if self._client:
            try:
                resp = self._client.get_scene_item_list(scene_name)
                return resp.scene_items
            except Exception as e:
                if self._is_connection_error(e):
                    self._handle_connection_lost()
                else:
                    logger.warning("Impossible de récupérer les items de la scène %s",
                                   scene_name, exc_info=True)
                return []
        return []

    def get_scene_item_id(self, scene_name: str, source_name: str) -> int | None:
        """Récupère l'ID d'un scene item par son nom de source."""
        if self._client:
            try:
                resp = self._client.get_scene_item_id(scene_name, source_name)
                return resp.scene_item_id
            except Exception as e:
                if self._is_connection_error(e):
                    self._handle_connection_lost()
                else:
                    logger.debug("Scene item introuvable : %s dans %s — %s",
                                 source_name, scene_name, e)
                return None
        return None

    def get_scene_item_transform(self, scene_name: str, item_id: int) -> dict | None:
        """Récupère le transform d'un scene item (lecture seule)."""
        if self._client:
            try:
                resp = self._client.get_scene_item_transform(scene_name, item_id)
                return resp.scene_item_transform
            except Exception as e:
                if self._is_connection_error(e):
                    self._handle_connection_lost()
                else:
                    logger.warning("Impossible de récupérer le transform de l'item %d",
                                   item_id, exc_info=True)
                return None
        return None

    def set_scene_item_transform(
        self, scene_name: str, item_id: int, transform: dict,
    ) -> bool:
        """Applique un transform à un scene item.

        Args:
            transform: dict avec les clés OBS (positionX, positionY,
                       boundsType, boundsWidth, boundsHeight, etc.)

        Retourne True si succès, False sinon.
        """
        if self._client:
            try:
                self._client.set_scene_item_transform(
                    scene_name, item_id, transform,
                )
                return True
            except Exception as e:
                if self._is_connection_error(e):
                    self._handle_connection_lost()
                else:
                    logger.warning("Impossible d'appliquer le transform à l'item %d — %s",
                                   item_id, e)
                return False
        return False

    def set_scene_item_enabled(
        self, scene_name: str, item_id: int, enabled: bool,
    ) -> bool:
        """Active ou désactive un scene item (visibilité dans la scène OBS)."""
        if self._client:
            try:
                self._client.set_scene_item_enabled(
                    scene_name, item_id, enabled,
                )
                return True
            except Exception as e:
                if self._is_connection_error(e):
                    self._handle_connection_lost()
                else:
                    logger.warning(
                        "Impossible de changer la visibilité de l'item %d — %s",
                        item_id, e,
                    )
                return False
        return False

    # -- Création de scènes et items -----------------------------------------

    def create_scene(self, scene_name: str) -> bool:
        """Crée une nouvelle scène dans OBS. Retourne True si succès."""
        if self._client:
            try:
                self._client.create_scene(scene_name)
                return True
            except Exception as e:
                if self._is_connection_error(e):
                    self._handle_connection_lost()
                else:
                    logger.warning("Impossible de créer la scène « %s » — %s",
                                   scene_name, e)
                return False
        return False

    def create_scene_item(
        self, scene_name: str, source_name: str, enabled: bool = True,
    ) -> int | None:
        """Ajoute une source existante à une scène. Retourne le sceneItemId ou None."""
        if self._client:
            try:
                resp = self._client.create_scene_item(
                    scene_name, source_name, enabled,
                )
                return resp.scene_item_id
            except Exception as e:
                if self._is_connection_error(e):
                    self._handle_connection_lost()
                else:
                    logger.warning(
                        "Impossible d'ajouter « %s » à la scène « %s » — %s",
                        source_name, scene_name, e,
                    )
                return None
        return None

    def set_current_program_scene(self, scene_name: str) -> bool:
        """Change la scène programme active dans OBS. Retourne True si succès."""
        if self._client:
            try:
                self._client.set_current_program_scene(scene_name)
                return True
            except Exception as e:
                if self._is_connection_error(e):
                    self._handle_connection_lost()
                else:
                    logger.warning(
                        "Impossible de changer la scène programme vers « %s » — %s",
                        scene_name, e,
                    )
                return False
        return False

    # -- Paramètres vidéo ----------------------------------------------------

    def get_video_settings(self) -> dict | None:
        """Récupère la résolution du canvas OBS.

        Retourne un dict avec 'base_width' et 'base_height', ou None.
        """
        if self._client:
            try:
                resp = self._client.get_video_settings()
                return {
                    "base_width": resp.base_width,
                    "base_height": resp.base_height,
                    "output_width": resp.output_width,
                    "output_height": resp.output_height,
                }
            except Exception as e:
                if self._is_connection_error(e):
                    self._handle_connection_lost()
                else:
                    logger.warning("Impossible de récupérer les paramètres vidéo",
                                   exc_info=True)
                return None
        return None
