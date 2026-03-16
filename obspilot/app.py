"""Application principale OBSpilot v3 — Studio intégré.

Architecture preview / rendu OBS :
- PresentationWindow : contenu seul (slides/navigateur), capturé par OBS
- Scène OBS : composition finale avec sources indépendantes (contenu + caméra)
- ControlWindow : panneau de contrôle, jamais capturé par OBS
- obs_composition : pilote les items de la scène OBS (positions, visibilité)
"""

import logging
import sys

logger = logging.getLogger("obspilot")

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

    # Fenêtre présentation — contenu seul (capturé par OBS comme source principale)
    # La caméra n'est PAS dans cette fenêtre — c'est un item de scène OBS distinct
    presentation = PresentationWindow(session)

    slide = SlideWidget(parent=presentation)
    browser = BrowserWidget(parent=presentation)

    presentation.set_slide_widget(slide)
    presentation.set_browser_widget(browser)

    # Layout manager — gère uniquement quel contenu est affiché
    layout_mgr = LayoutManager(presentation, session)  # noqa: F841

    # CameraWidget — outil de contrôle, PAS dans la fenêtre capturée par OBS
    # Reste disponible pour preview dans ControlWindow (future intégration)
    camera = CameraWidget(obs_client)

    # Configuration persistante (JSON)
    from obspilot.services.auto_setup import detect_sources, run_auto_setup
    from obspilot.services.obs_composition import (
        apply_scene_layout,
        log_setup_report,
        validate_obs_setup,
    )
    from obspilot.services.setup_config import load_config, save_config

    setup_config = load_config()

    # Fenêtre contrôle
    control = ControlWindow(
        session=session,
        obs_client=obs_client,
        slide_deck=slide_deck,
        presentation_window=presentation,
        camera_widget=camera,
        image_repo=image_repo,
        expose_repo=expose_repo,
        favorite_repo=favorite_repo,
        cue_repo=cue_repo,
        library_dir=library_dir,
        setup_config=setup_config,
    )

    # Polling caméra pour preview de contrôle (pas pour le rendu OBS)
    obs_client.connected.connect(camera.start_polling)
    obs_client.disconnected.connect(camera.stop_polling)

    def _on_obs_connected():
        # Détection automatique des sources manquantes (non-destructif)
        detected = detect_sources(obs_client, setup_config)
        if detected:
            for role, source in detected.items():
                setattr(setup_config, role, source)
                logger.info("Auto-détection : %s → « %s »", role, source)
            save_config(setup_config)

        # Auto-setup : crée la scène et ajoute les sources si nécessaire
        result = run_auto_setup(obs_client, setup_config)
        if result.scene_created:
            logger.info("Auto-setup : scène créée")
        for src in result.sources_added:
            logger.info("Auto-setup : source « %s » ajoutée", src)
        for w in result.warnings:
            logger.warning("Auto-setup : %s", w)
        for e in result.errors:
            logger.error("Auto-setup : %s", e)

        # Rafraîchir le panneau de sources (reflète détection + auto-setup)
        control._source_panel.refresh()

        # Mettre à jour la source caméra pour la preview
        camera.source_name = setup_config.camera_source

        # Feedback visuel dans la status bar
        parts = []
        if result.scene_created:
            parts.append("scène créée")
        if result.sources_added:
            parts.append(f"{len(result.sources_added)} source(s) ajoutée(s)")
        if detected:
            parts.append(f"{len(detected)} source(s) détectée(s)")
        if result.warnings:
            parts.append(f"{len(result.warnings)} avertissement(s)")
        if parts:
            control.show_setup_status("Auto-setup : " + ", ".join(parts))
        elif result.ok:
            control.show_setup_status("Setup OBS OK")

        # Validation transitoire post-setup
        report = validate_obs_setup(
            obs_client, setup_config.scene_name,
            setup_config.main_source, setup_config.camera_source,
        )
        log_setup_report(report)

        if report.all_ok:
            apply_scene_layout(
                obs_client, setup_config.scene_name,
                setup_config.main_source, setup_config.camera_source,
                session.layout,
                top_right_source=setup_config.top_right_source,
            )

    obs_client.connected.connect(_on_obs_connected)

    # Changement de layout → piloter la scène OBS (pas la preview)
    def _on_layout_changed(mode):
        if obs_client.is_connected:
            apply_scene_layout(
                obs_client, setup_config.scene_name,
                setup_config.main_source, setup_config.camera_source,
                mode,
                top_right_source=setup_config.top_right_source,
            )

    session.layout_changed.connect(_on_layout_changed)

    # Changement de sources → re-appliquer le layout + auto-setup
    def _on_sources_changed():
        if obs_client.is_connected:
            run_auto_setup(obs_client, setup_config)
            camera.source_name = setup_config.camera_source
            apply_scene_layout(
                obs_client, setup_config.scene_name,
                setup_config.main_source, setup_config.camera_source,
                session.layout,
                top_right_source=setup_config.top_right_source,
            )

    control._source_panel.sources_changed.connect(_on_sources_changed)

    # Fermer la DB proprement à la fermeture de l'app
    app.aboutToQuit.connect(close_db)

    # Afficher les deux fenêtres
    presentation.show()
    control.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
