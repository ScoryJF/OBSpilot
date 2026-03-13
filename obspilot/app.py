"""Application principale OBSpilot v3 — Studio intégré."""

import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

from PySide6.QtWidgets import QApplication

from obspilot.controls.main_window import ControlWindow
from obspilot.db import (
    CueRepository,
    ExposeRepository,
    FavoriteRepository,
    ImageRepository,
    close_db,
    init_db,
)
from obspilot.db.connection import get_library_dir
from obspilot.models.session import Session
from obspilot.models.slide_deck import SlideDeck
from obspilot.obs_client import OBSClient
from obspilot.presentation.browser_widget import BrowserWidget
from obspilot.presentation.camera_widget import CameraWidget
from obspilot.presentation.layout_manager import LayoutManager
from obspilot.presentation.slide_widget import SlideWidget
from obspilot.presentation.window import PresentationWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("OBSpilot")
    app.setStyle("Fusion")

    # Palette sombre globale
    from PySide6.QtGui import QColor, QPalette

    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#2b2b2b"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#ddd"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#1e1e1e"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#2b2b2b"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#ddd"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#3a3a3a"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#ddd"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#2196f3"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("white"))
    app.setPalette(palette)

    # Base de données
    conn = init_db()
    library_dir = get_library_dir()
    image_repo = ImageRepository(conn, library_dir)
    expose_repo = ExposeRepository(conn)
    favorite_repo = FavoriteRepository(conn)
    cue_repo = CueRepository(conn)

    # Objets partagés
    session = Session()
    obs_client = OBSClient()
    slide_deck = SlideDeck()

    # Fenêtre présentation (frameless, capturée par OBS)
    presentation = PresentationWindow(session)

    # Widgets de présentation
    camera = CameraWidget(obs_client, parent=presentation)
    slide = SlideWidget(parent=presentation)
    browser = BrowserWidget(parent=presentation)

    presentation.set_camera_widget(camera)
    presentation.set_slide_widget(slide)
    presentation.set_browser_widget(browser)

    # Layout manager
    layout_mgr = LayoutManager(presentation, session)  # noqa: F841

    # Fenêtre contrôle
    control = ControlWindow(
        session=session,
        obs_client=obs_client,
        slide_deck=slide_deck,
        presentation_window=presentation,
        image_repo=image_repo,
        expose_repo=expose_repo,
        favorite_repo=favorite_repo,
        cue_repo=cue_repo,
        library_dir=library_dir,
    )

    # Démarrer le polling caméra quand connecté
    obs_client.connected.connect(camera.start_polling)
    obs_client.disconnected.connect(camera.stop_polling)

    # Validation du setup OBS à la connexion (lecture seule, aucun transform)
    from obspilot.config import OBS_CAMERA_SOURCE, OBS_MAIN_SOURCE, OBS_SCENE
    from obspilot.services.obs_composition import log_setup_report, validate_obs_setup

    def _validate_obs_setup():
        report = validate_obs_setup(obs_client, OBS_SCENE, OBS_MAIN_SOURCE, OBS_CAMERA_SOURCE)
        log_setup_report(report)

    obs_client.connected.connect(_validate_obs_setup)

    # Fermer la DB proprement à la fermeture de l'app
    app.aboutToQuit.connect(close_db)

    # Afficher les deux fenêtres
    presentation.show()
    control.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
