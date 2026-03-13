"""Fenêtre de contrôle principale — jamais capturée par OBS."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDockWidget,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QPushButton,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from obspilot.controls.bookmarks_panel import BookmarksPanel
from obspilot.controls.connection_dialog import ConnectionDialog
from obspilot.controls.layout_selector import LayoutSelector
from obspilot.controls.notes_panel import NotesPanel
from obspilot.controls.recording_panel import RecordingPanel
from obspilot.controls.timeline_bar import TimelineBar
from obspilot.models.session import ContentSource, LayoutMode, Session
from obspilot.models.slide_deck import SlideDeck
from obspilot.obs_client import OBSClient
from obspilot.services.cues import CueSheet, format_driving_notes
from obspilot.services.diagnostics import Severity, format_warnings, run_diagnostics
from obspilot.services.next_action import determine_next_action, format_next_action
from obspilot.services.presentation_mode import (
    PresentationMode,
    determine_mode_with_history,
    format_mode,
)
from obspilot.services.recommendations import format_recommendations, get_recommendations
from obspilot.services.session_summary import build_session_summary

if TYPE_CHECKING:
    from obspilot.db.protocols import (
        CueRepoProtocol,
        ExposeRepoProtocol,
        FavoriteRepoProtocol,
        ImageRepoProtocol,
    )


class ControlWindow(QMainWindow):
    """Fenêtre de contrôle avec tous les panneaux de pilotage."""

    def __init__(self, session: Session, obs_client: OBSClient, slide_deck: SlideDeck,
                 presentation_window=None,
                 camera_widget=None,
                 image_repo: ImageRepoProtocol | None = None,
                 expose_repo: ExposeRepoProtocol | None = None,
                 favorite_repo: FavoriteRepoProtocol | None = None,
                 cue_repo: CueRepoProtocol | None = None,
                 library_dir: Path | None = None,
                 parent=None):
        super().__init__(parent)
        self.session = session
        self.obs_client = obs_client
        self.slide_deck = slide_deck
        self.presentation_window = presentation_window
        self._camera_widget = camera_widget
        self._image_repo = image_repo
        self._expose_repo = expose_repo
        self._favorite_repo = favorite_repo
        self._cue_repo = cue_repo
        self._library_dir = library_dir

        self.setWindowTitle("OBSpilot — Contrôle")
        self.resize(900, 600)
        self.setStyleSheet("""
            QMainWindow { background: #2b2b2b; }
            QLabel { color: #ddd; }
            QDockWidget { color: #ddd; }
            QDockWidget::title {
                background: #333; padding: 4px; text-align: left;
            }
        """)

        self._previous_mode: PresentationMode | None = None
        self.cue_sheet = CueSheet()
        self._focus_mode = False
        self._focus_hidden_widgets: list[QWidget] = []

        self._build_ui()
        self._connect_signals()
        self._install_key_filter()
        self._refresh_diagnostics()
        self._restore_geometry()
        self._restore_preferences()

    def _build_ui(self):
        # Widget central
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(8)

        # Barre de connexion
        conn_bar_widget = QWidget()
        conn_bar = QHBoxLayout(conn_bar_widget)
        conn_bar.setContentsMargins(0, 0, 0, 0)
        self._status_indicator = QLabel("●")
        self._status_indicator.setStyleSheet("color: gray; font-size: 16px;")
        self._status_label = QLabel("Déconnecté")
        self._status_label.setStyleSheet("color: gray;")

        self._connect_btn = QPushButton("Connexion OBS")
        self._connect_btn.setStyleSheet(
            "QPushButton { background: #2196f3; color: white; padding: 6px 12px; border: none; }"
            "QPushButton:hover { background: #42a5f5; }"
        )
        self._connect_btn.clicked.connect(self._open_connection_dialog)

        conn_bar.addWidget(self._status_indicator)
        conn_bar.addWidget(self._status_label)
        conn_bar.addStretch()
        conn_bar.addWidget(self._connect_btn)
        main_layout.addWidget(conn_bar_widget)
        self._focus_hidden_widgets.append(conn_bar_widget)

        # Sélecteur de layout
        self._layout_selector = LayoutSelector(self.session)
        main_layout.addWidget(self._layout_selector)
        self._focus_hidden_widgets.append(self._layout_selector)

        # Source de contenu : slides / navigateur
        source_bar_widget = QWidget()
        source_bar = QHBoxLayout(source_bar_widget)
        source_bar.setContentsMargins(0, 0, 0, 0)
        self._slides_btn = QPushButton("Slides")
        self._browser_btn = QPushButton("Navigateur")
        self._open_folder_btn = QPushButton("📁 Ouvrir dossier")

        for btn in (self._slides_btn, self._browser_btn):
            btn.setCheckable(True)
            btn.setStyleSheet("""
                QPushButton {
                    background: #3a3a3a; color: #ccc; border: none; padding: 6px 12px;
                }
                QPushButton:checked { background: #4caf50; color: white; }
            """)

        self._slides_btn.setChecked(True)
        self._slides_btn.clicked.connect(lambda: self._set_content_source(ContentSource.SLIDES))
        self._browser_btn.clicked.connect(lambda: self._set_content_source(ContentSource.BROWSER))
        self._open_folder_btn.setStyleSheet(
            "QPushButton { background: #555; color: white; padding: 6px 12px; border: none; }"
        )
        self._open_folder_btn.clicked.connect(self._open_slide_folder)

        source_bar.addWidget(self._slides_btn)
        source_bar.addWidget(self._browser_btn)
        source_bar.addWidget(self._open_folder_btn)
        source_bar.addStretch()
        main_layout.addWidget(source_bar_widget)
        self._focus_hidden_widgets.append(source_bar_widget)

        # Sélection source caméra
        camera_bar_widget = QWidget()
        camera_bar = QHBoxLayout(camera_bar_widget)
        camera_bar.setContentsMargins(0, 0, 0, 0)
        camera_label = QLabel("Source caméra :")
        camera_label.setStyleSheet("color: #aaa;")
        self._camera_combo = QComboBox()
        self._camera_combo.setStyleSheet(
            "QComboBox { background: #3a3a3a; color: #ddd; "
            "padding: 4px; border: 1px solid #555; }"
        )
        self._camera_combo.setMinimumWidth(200)
        self._camera_combo.addItem("— Aucune —", "")
        self._camera_combo.currentIndexChanged.connect(self._on_camera_source_changed)

        self._refresh_camera_btn = QPushButton("↻")
        self._refresh_camera_btn.setToolTip("Rafraîchir les sources")
        self._refresh_camera_btn.setStyleSheet(
            "QPushButton { background: #555; color: white; "
            "padding: 4px 8px; border: none; }"
        )
        self._refresh_camera_btn.clicked.connect(self._refresh_camera_sources)

        camera_bar.addWidget(camera_label)
        camera_bar.addWidget(self._camera_combo)
        camera_bar.addWidget(self._refresh_camera_btn)
        camera_bar.addStretch()
        main_layout.addWidget(camera_bar_widget)
        self._focus_hidden_widgets.append(camera_bar_widget)

        # Section Exposés
        if self._expose_repo is not None:
            expose_bar_widget = QWidget()
            expose_bar = QHBoxLayout(expose_bar_widget)
            expose_bar.setContentsMargins(0, 0, 0, 0)
            expose_label = QLabel("Exposé :")
            expose_label.setStyleSheet("color: #aaa;")
            self._expose_combo = QComboBox()
            self._expose_combo.setStyleSheet(
                "QComboBox { background: #3a3a3a; color: #ddd; "
                "padding: 4px; border: 1px solid #555; }"
            )
            self._expose_combo.setMinimumWidth(200)

            new_expose_btn = QPushButton("Nouveau")
            new_expose_btn.setStyleSheet(
                "QPushButton { background: #4caf50; color: white; padding: 4px 8px; border: none; }"
            )
            new_expose_btn.clicked.connect(self._new_expose)

            open_expose_btn = QPushButton("Ouvrir")
            open_expose_btn.setStyleSheet(
                "QPushButton { background: #2196f3; color: white; padding: 4px 8px; border: none; }"
            )
            open_expose_btn.clicked.connect(self._open_expose)

            import_expose_btn = QPushButton("Importer dossier")
            import_expose_btn.setStyleSheet(
                "QPushButton { background: #ff9800; color: white; padding: 4px 8px; border: none; }"
            )
            import_expose_btn.clicked.connect(self._import_folder_as_expose)

            add_slide_btn = QPushButton("+ Slide")
            add_slide_btn.setStyleSheet(
                "QPushButton { background: #9c27b0; color: white; "
                "padding: 4px 8px; border: none; }"
            )
            add_slide_btn.clicked.connect(self._add_slide_to_expose)

            expose_bar.addWidget(expose_label)
            expose_bar.addWidget(self._expose_combo)
            expose_bar.addWidget(new_expose_btn)
            expose_bar.addWidget(open_expose_btn)
            expose_bar.addWidget(import_expose_btn)
            expose_bar.addWidget(add_slide_btn)
            expose_bar.addStretch()
            main_layout.addWidget(expose_bar_widget)
            self._focus_hidden_widgets.append(expose_bar_widget)
            self._refresh_expose_combo()

        # Slide info
        self._slide_info = QLabel("Aucune slide chargée")
        self._slide_info.setStyleSheet("color: #aaa; font-size: 13px;")
        main_layout.addWidget(self._slide_info)
        self._focus_hidden_widgets.append(self._slide_info)

        # Navigation slides
        nav_layout = QHBoxLayout()
        self._prev_btn = QPushButton("← Précédent")
        self._next_btn = QPushButton("Suivant →")
        for btn in (self._prev_btn, self._next_btn):
            btn.setStyleSheet(
                "QPushButton { background: #444; color: white; padding: 8px 16px; border: none; }"
                "QPushButton:hover { background: #555; }"
            )
        self._prev_btn.clicked.connect(self._prev_slide)
        self._next_btn.clicked.connect(self._next_slide)
        nav_layout.addWidget(self._prev_btn)
        nav_layout.addStretch()
        nav_layout.addWidget(self._next_btn)
        main_layout.addLayout(nav_layout)

        # Enregistrement
        self._recording_panel = RecordingPanel(self.obs_client)
        main_layout.addWidget(self._recording_panel)

        # Plein écran toggle
        fullscreen_bar_widget = QWidget()
        fullscreen_bar = QHBoxLayout(fullscreen_bar_widget)
        fullscreen_bar.setContentsMargins(0, 0, 0, 0)
        self._fullscreen_check = QCheckBox("Plein écran présentation (F11)")
        self._fullscreen_check.setStyleSheet("color: #ccc;")
        self._fullscreen_check.toggled.connect(self._toggle_fullscreen)
        fullscreen_bar.addWidget(self._fullscreen_check)
        fullscreen_bar.addStretch()
        main_layout.addWidget(fullscreen_bar_widget)
        self._focus_hidden_widgets.append(fullscreen_bar_widget)

        # Simulation viewport navigateur (Mobile / Tablette / PC)
        viewport_bar_widget = QWidget()
        viewport_bar = QHBoxLayout(viewport_bar_widget)
        viewport_bar.setContentsMargins(0, 0, 0, 0)
        viewport_label = QLabel("Viewport web :")
        viewport_label.setStyleSheet("color: #aaa;")
        viewport_bar.addWidget(viewport_label)

        preset_style = (
            "QPushButton { background: #3a3a3a; color: #ccc; "
            "border: none; padding: 6px 10px; }"
            "QPushButton:checked { background: #2196f3; color: white; }"
        )
        self._viewport_presets: list[QPushButton] = []
        presets = [
            ("Mobile", 375),
            ("Tablette", 768),
            ("PC", 1920),
        ]
        for label, vw in presets:
            btn = QPushButton(f"{label}\n{vw}px")
            btn.setCheckable(True)
            btn.setStyleSheet(preset_style)
            btn.clicked.connect(lambda checked, bvw=vw, b=btn:
                                self._apply_viewport_preset(bvw, b))
            viewport_bar.addWidget(btn)
            self._viewport_presets.append(btn)

        viewport_bar.addStretch()
        main_layout.addWidget(viewport_bar_widget)
        self._focus_hidden_widgets.append(viewport_bar_widget)

        main_layout.addStretch()

        # Docks
        # Preview caméra (outil de contrôle — distinct du rendu OBS)
        if isinstance(self._camera_widget, QWidget):
            self._camera_dock = QDockWidget("Preview caméra")
            self._camera_dock.setWidget(self._camera_widget)
            self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._camera_dock)
        else:
            self._camera_dock = None

        # Timeline
        self._timeline = TimelineBar(self.slide_deck, cue_sheet=self.cue_sheet)
        timeline_dock = QDockWidget("Timeline")
        timeline_dock.setWidget(self._timeline)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, timeline_dock)

        # Notes
        self._notes_panel = NotesPanel(self.slide_deck)
        notes_dock = QDockWidget("Notes")
        notes_dock.setWidget(self._notes_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, notes_dock)

        # Favoris
        self._bookmarks_panel = BookmarksPanel(favorite_repo=self._favorite_repo)
        self._bookmarks_dock = QDockWidget("Favoris")
        self._bookmarks_dock.setWidget(self._bookmarks_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._bookmarks_dock)
        self._focus_hidden_widgets.append(self._bookmarks_dock)

        # Status bar
        self._statusbar = QStatusBar()
        self._statusbar.setStyleSheet("color: #888;")
        self.setStatusBar(self._statusbar)
        self._statusbar.showMessage("OBSpilot v3.0.0 — Prêt")

        # Indicateur diagnostics (permanent dans la status bar)
        self._diag_label = QLabel("")
        self._diag_label.setStyleSheet("color: #888; padding: 0 8px;")
        self._statusbar.addPermanentWidget(self._diag_label)

        # Bouton action rapide (visible seulement quand pertinent)
        self._action_btn = QPushButton("")
        self._action_btn.setStyleSheet(
            "QPushButton { background: #3a3a3a; color: #ddd; border: none; "
            "padding: 2px 8px; font-size: 11px; }"
            "QPushButton:hover { background: #555; }"
        )
        self._action_btn.setVisible(False)
        self._action_btn.clicked.connect(self._on_action_btn_clicked)
        self._statusbar.addPermanentWidget(self._action_btn)
        self._current_action_id: str = ""

    def _connect_signals(self):
        self.session.connection_changed.connect(self._on_connection_changed)
        self.session.slide_changed.connect(self._on_slide_changed)
        self.session.content_source_changed.connect(self._on_content_source_changed)
        self.obs_client.connected.connect(lambda: self._set_connected(True))
        self.obs_client.connected.connect(self._refresh_camera_sources)
        self.obs_client.disconnected.connect(lambda: self._set_connected(False))
        self.obs_client.error.connect(self._on_obs_error)
        self._timeline.slide_clicked.connect(self._goto_slide)
        self._bookmarks_panel.url_selected.connect(self._on_bookmark_selected)
        # Signaux de mutation timeline
        self._timeline.slides_reordered.connect(self._on_slides_reordered)
        self._timeline.slides_deleted.connect(self._on_slides_deleted)
        self._timeline.slides_duplicated.connect(self._on_slides_duplicated)
        self._timeline.insert_requested.connect(self._on_insert_requested)
        # Rafraîchir les diagnostics sur les changements d'état
        self.session.connection_changed.connect(lambda _: self._refresh_diagnostics())
        self.session.slide_changed.connect(lambda _: self._refresh_diagnostics())
        self.session.layout_changed.connect(lambda _: self._refresh_diagnostics())

    def _install_key_filter(self):
        self.installEventFilter(self)

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        from PySide6.QtWidgets import QLineEdit, QTextEdit

        if event.type() == QEvent.Type.KeyPress:
            # Ne pas intercepter si le focus est dans un champ texte
            focus = self.focusWidget()
            if isinstance(focus, (QLineEdit, QTextEdit)):
                return False

            key = event.key()
            if key in (Qt.Key.Key_Right, Qt.Key.Key_Space):
                self._next_slide()
                return True
            if key == Qt.Key.Key_Left:
                self._prev_slide()
                return True
            if key == Qt.Key.Key_R:
                self._recording_panel.trigger_record()
                return True
            if key == Qt.Key.Key_P:
                self._recording_panel.trigger_pause()
                return True
            if key == Qt.Key.Key_S:
                self._recording_panel.trigger_stop()
                return True
            if key == Qt.Key.Key_F11:
                self._toggle_fullscreen_key()
                return True
            if key in (Qt.Key.Key_1, Qt.Key.Key_2, Qt.Key.Key_3, Qt.Key.Key_4):
                mode = LayoutMode(key - Qt.Key.Key_0)
                self.session.layout = mode
                return True
            if key == Qt.Key.Key_F6:
                self._toggle_focus_mode()
                return True
            modifiers = event.modifiers()
            if modifiers == Qt.KeyboardModifier.ControlModifier:
                if key == Qt.Key.Key_O:
                    self._open_slide_folder()
                    return True
        return super().eventFilter(obj, event)

    def _open_connection_dialog(self):
        if self.session.connected:
            self.obs_client.disconnect()
            return
        dialog = ConnectionDialog(self)
        if dialog.exec():
            self.obs_client.connect(dialog.host, dialog.port, dialog.password)

    def _set_connected(self, connected: bool):
        self.session.connected = connected

    def _on_connection_changed(self, connected: bool):
        if connected:
            self._status_indicator.setStyleSheet("color: #4caf50; font-size: 16px;")
            self._status_label.setText("Connecté")
            self._status_label.setStyleSheet("color: #4caf50;")
            self._connect_btn.setText("Déconnecter")
            self._connect_btn.setStyleSheet(
                "QPushButton { background: #f44336; color: white; padding: 6px 12px;"
                " border: none; }"
            )
            self._statusbar.showMessage("Connecté à OBS")
        else:
            self._status_indicator.setStyleSheet("color: gray; font-size: 16px;")
            self._status_label.setText("Déconnecté")
            self._status_label.setStyleSheet("color: gray;")
            self._connect_btn.setText("Connexion OBS")
            self._connect_btn.setStyleSheet(
                "QPushButton { background: #2196f3; color: white; padding: 6px 12px;"
                " border: none; }"
                "QPushButton:hover { background: #42a5f5; }"
            )
            self._statusbar.showMessage("Déconnecté d'OBS")

    def _set_content_source(self, source: ContentSource):
        self.session.content_source = source

    def _on_content_source_changed(self, source: ContentSource):
        self._slides_btn.setChecked(source == ContentSource.SLIDES)
        self._browser_btn.setChecked(source == ContentSource.BROWSER)

    def _open_slide_folder(self, folder: str | None = None):
        if folder is None:
            folder = QFileDialog.getExistingDirectory(self, "Ouvrir dossier de slides")
        if folder:
            path = Path(folder)
            if not path.is_dir():
                return
            self.slide_deck.load_folder(path)
            self._timeline.load_slides()
            if len(self.slide_deck) > 0:
                self._goto_slide(0)
            self._statusbar.showMessage(f"Chargé {len(self.slide_deck)} slides")
            self._refresh_diagnostics()

    def _goto_slide(self, index: int):
        if 0 <= index < len(self.slide_deck):
            self.session.current_slide = index

    def _next_slide(self):
        if len(self.slide_deck) > 0:
            new_idx = min(self.session.current_slide + 1, len(self.slide_deck) - 1)
            self._goto_slide(new_idx)

    def _prev_slide(self):
        if len(self.slide_deck) > 0:
            new_idx = max(self.session.current_slide - 1, 0)
            self._goto_slide(new_idx)

    def _on_slide_changed(self, index: int):
        self._slide_info.setText(f"Slide {index + 1} / {len(self.slide_deck)}")
        self._timeline.set_current(index)
        self._notes_panel.set_slide(index)
        # Afficher la slide dans la fenêtre présentation
        if self.presentation_window and self.presentation_window.slide_widget:
            slide = self.slide_deck[index]
            self.presentation_window.slide_widget.show_slide(slide)

    def _toggle_fullscreen(self, checked: bool):
        if self.presentation_window:
            if checked:
                self.presentation_window.showFullScreen()
            else:
                self.presentation_window.showNormal()

    def _toggle_fullscreen_key(self):
        self._fullscreen_check.setChecked(not self._fullscreen_check.isChecked())

    def _toggle_focus_mode(self):
        """Active/désactive le mode focus (F6)."""
        self._focus_mode = not self._focus_mode
        for widget in self._focus_hidden_widgets:
            widget.setVisible(not self._focus_mode)
        if self._focus_mode:
            self._statusbar.showMessage("Mode focus activé (F6 pour désactiver)")
        else:
            self._statusbar.showMessage("Mode focus désactivé")

    @property
    def focus_mode(self) -> bool:
        """True si le mode focus est actif."""
        return self._focus_mode

    def _on_obs_error(self, message: str):
        self._statusbar.showMessage(f"Erreur OBS : {message}", 5000)

    def _on_bookmark_selected(self, url: str):
        self.session.content_source = ContentSource.BROWSER
        if self.presentation_window and self.presentation_window.browser_widget:
            self.presentation_window.browser_widget.navigate_to(url)

    # -- Source caméra ---------------------------------------------------

    def _refresh_camera_sources(self):
        """Recharge la liste des sources disponibles depuis OBS."""
        current = self._camera_combo.currentData()
        # Fallback : source mémorisée si aucune sélection active
        if not current:
            settings = QSettings("OBSpilot", "OBSpilot")
            current = settings.value("prefs/camera_source", "")

        self._camera_combo.blockSignals(True)
        self._camera_combo.clear()
        self._camera_combo.addItem("— Aucune —", "")

        if self.obs_client.is_connected:
            sources = self.obs_client.get_input_list()
            for name in sources:
                self._camera_combo.addItem(name, name)

            # Restaurer la sélection précédente si toujours disponible
            if current:
                idx = self._camera_combo.findData(current)
                if idx >= 0:
                    self._camera_combo.setCurrentIndex(idx)

        self._camera_combo.blockSignals(False)
        # Appliquer la sélection courante
        self._on_camera_source_changed(self._camera_combo.currentIndex())

    def _on_camera_source_changed(self, index: int):
        """Applique le changement de source caméra au widget de preview."""
        source_name = self._camera_combo.currentData() or ""
        if self._camera_widget:
            self._camera_widget.source_name = source_name

    # -- Exposés ---------------------------------------------------------

    def _refresh_expose_combo(self):
        """Recharge la liste des exposés dans le combo."""
        if self._expose_repo is None:
            return
        self._expose_combo.clear()
        self._expose_combo.addItem("— Sélectionner —", "")
        for exp in self._expose_repo.list_exposes():
            self._expose_combo.addItem(exp.name, exp.id)

    def _new_expose(self):
        """Crée un nouvel exposé vide."""
        if self._expose_repo is None:
            return
        name, ok = QInputDialog.getText(self, "Nouvel exposé", "Nom de l'exposé :")
        if not ok or not name.strip():
            return
        self._expose_repo.create(name.strip())
        self._refresh_expose_combo()
        self._statusbar.showMessage(f"Exposé « {name.strip()} » créé")

    def _open_expose(self):
        """Ouvre l'exposé sélectionné dans le combo."""
        if self._expose_repo is None or self._library_dir is None:
            return
        # Sauvegarder les cues de l'exposé précédent
        self._save_cues()
        expose_id = self._expose_combo.currentData()
        if not expose_id:
            return
        detail = self._expose_repo.get_detail(expose_id)
        if detail is None:
            return
        self.slide_deck.load_expose(detail, self._library_dir, self._expose_repo,
                                    self._image_repo)
        # Charger les cues depuis la DB
        if self._cue_repo is not None:
            self.cue_sheet = self._cue_repo.load(expose_id)
            self._timeline.set_cue_sheet(self.cue_sheet)
        else:
            self.cue_sheet = CueSheet()
            self._timeline.set_cue_sheet(self.cue_sheet)
        self._timeline.load_slides()
        if len(self.slide_deck) > 0:
            self._goto_slide(0)
        self._statusbar.showMessage(f"Exposé « {detail.name} » — {len(self.slide_deck)} slides")
        self._refresh_diagnostics()

    def _add_slide_to_expose(self):
        """Ajoute une image à l'exposé actuellement ouvert."""
        if self._image_repo is None or self._expose_repo is None:
            return
        if not self.slide_deck.is_expose:
            self._statusbar.showMessage("Ouvrez d'abord un exposé")
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self, "Ajouter une slide",
            filter="Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp)",
        )
        if not file_path:
            return

        record = self._image_repo.import_image(Path(file_path))
        position = len(self.slide_deck)
        self._expose_repo.add_image(
            self.slide_deck._expose_id, record.id, position
        )

        # Recharger l'exposé pour mettre à jour l'affichage
        detail = self._expose_repo.get_detail(self.slide_deck._expose_id)
        self.slide_deck.load_expose(detail, self._library_dir, self._expose_repo,
                                    self._image_repo)
        self._timeline.load_slides()
        self._goto_slide(position)
        self._statusbar.showMessage(
            f"Slide « {record.original_name} » ajoutée (position {position + 1})"
        )

    def _import_folder_as_expose(self):
        """Importe un dossier d'images comme nouvel exposé."""
        if self._image_repo is None or self._expose_repo is None or self._library_dir is None:
            return
        folder = QFileDialog.getExistingDirectory(self, "Importer un dossier comme exposé")
        if not folder:
            return
        name, ok = QInputDialog.getText(
            self, "Nom de l'exposé", "Nom :", text=Path(folder).name
        )
        if not ok or not name.strip():
            return

        records = self._image_repo.import_folder(Path(folder))
        if not records:
            self._statusbar.showMessage("Aucune image trouvée dans le dossier")
            return

        image_ids = [r.id for r in records]
        self._expose_repo.create_from_images(name.strip(), image_ids)
        self._refresh_expose_combo()
        self._statusbar.showMessage(
            f"Exposé « {name.strip()} » créé avec {len(records)} images"
        )

    # -- Simulation viewport navigateur ------------------------------------

    def _apply_viewport_preset(self, viewport_width: int,
                               active_btn: QPushButton):
        """Simule un viewport web via le zoom du navigateur.

        Un 2e clic sur le même bouton désactive la simulation.
        """
        browser = (self.presentation_window.browser_widget
                   if self.presentation_window else None)
        if browser is None:
            return

        if active_btn.isChecked():
            for btn in self._viewport_presets:
                if btn is not active_btn:
                    btn.setChecked(False)
            browser.set_device_viewport(viewport_width)
            self._statusbar.showMessage(
                f"Viewport web simulé : {viewport_width}px")
        else:
            browser.set_device_viewport(None)
            self._statusbar.showMessage("Viewport web : taille native")

    # -- Handlers mutation slides ------------------------------------------

    def _on_slides_reordered(self, indices: list[int], target_pos: int):
        self.slide_deck.reorder(indices, target_pos)
        self._reload_timeline()

    def _on_slides_deleted(self, indices: list[int]):
        self.slide_deck.delete_slides(indices)
        self._reload_timeline()
        # Ajuster l'index courant
        if len(self.slide_deck) == 0:
            self._slide_info.setText("Aucune slide chargée")
        else:
            new_idx = min(self.session.current_slide, len(self.slide_deck) - 1)
            self._goto_slide(new_idx)

    def _on_slides_duplicated(self, indices: list[int]):
        self.slide_deck.duplicate_slides(indices)
        self._reload_timeline()

    def _on_insert_requested(self, position: int):
        if self._image_repo is None or not self.slide_deck.is_expose:
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Insérer une slide",
            filter="Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp)",
        )
        if not file_path:
            return
        record = self._image_repo.import_image(Path(file_path))
        self.slide_deck.insert_slide(record.id, position)
        self._reload_timeline()
        self._goto_slide(position)

    def _reload_timeline(self):
        """Recharge la timeline après une mutation du deck."""
        self._timeline.load_slides()
        if len(self.slide_deck) > 0:
            idx = min(self.session.current_slide, len(self.slide_deck) - 1)
            self._timeline.set_current(idx)
        self._refresh_diagnostics()

    # -- Diagnostics -------------------------------------------------------

    def _refresh_diagnostics(self):
        """Met à jour l'indicateur de diagnostics et recommandations."""
        summary = build_session_summary(self.session, self.slide_deck, self.obs_client)
        warnings = run_diagnostics(summary)
        recs = get_recommendations(summary)

        # Texte du label
        parts = []
        if warnings:
            errors = sum(1 for w in warnings if w.severity == Severity.ERROR)
            warns = sum(1 for w in warnings if w.severity == Severity.WARNING)
            if errors:
                parts.append(f"{errors} erreur{'s' if errors > 1 else ''}")
            if warns:
                parts.append(f"{warns} alerte{'s' if warns > 1 else ''}")
        if recs:
            parts.append(f"{len(recs)} conseil{'s' if len(recs) > 1 else ''}")

        # Mode de présentation (calculé dans tous les cas)
        mode = determine_mode_with_history(summary, self._previous_mode)
        self._previous_mode = mode

        # Notes de conduite (cues slide courante + suivante)
        driving_notes = self._build_driving_notes(summary)

        if not parts:
            tip_parts = [format_mode(mode)]
            if driving_notes:
                tip_parts.append(driving_notes)
            self._diag_label.setText("")
            self._diag_label.setToolTip("\n\n".join(tip_parts))
            self._diag_label.setStyleSheet("color: #888; padding: 0 8px;")
            self._update_action_button(None)
            return

        # Couleur : rouge si erreurs, orange si warnings, bleu si conseils seuls
        if warnings and any(w.severity == Severity.ERROR for w in warnings):
            color = "#f44336"
        elif warnings:
            color = "#ff9800"
        else:
            color = "#64b5f6"

        self._diag_label.setStyleSheet(f"color: {color}; padding: 0 8px;")
        self._diag_label.setText(" | ".join(parts))

        # Tooltip : mode + notes de conduite + action suivante + diagnostics + recommandations
        action = determine_next_action(summary)
        tooltip_parts = [format_mode(mode)]
        if driving_notes:
            tooltip_parts.append(driving_notes)
        tooltip_parts.append(format_next_action(action))
        if warnings:
            tooltip_parts.append(format_warnings(warnings))
        if recs:
            tooltip_parts.append(format_recommendations(recs))
        self._diag_label.setToolTip("\n\n".join(tooltip_parts))

        # Bouton action rapide
        self._update_action_button(action)

    def _build_driving_notes(self, summary) -> str:
        """Retourne les notes de conduite pour la slide courante et suivante."""
        idx = summary.current_slide_index
        if idx is None:
            return ""
        current_cues = self.cue_sheet.get(idx)
        next_idx = idx + 1
        next_cues = []
        if next_idx < summary.total_slides:
            next_cues = self.cue_sheet.get(next_idx)
        if not current_cues and not next_cues:
            return ""
        return format_driving_notes(
            current_cues, next_cues,
            current_index=idx,
            next_index=next_idx if next_cues else None,
        )

    # Actions actionnables depuis le bouton (source_id → label bouton)
    _ACTIONABLE = {
        "connect_obs": "Connecter",
        "load_slides": "Ouvrir dossier",
        "switch_to_content": "Layout contenu",
        "resume_recording": "Reprendre REC",
        "start_recording": "Lancer REC",
    }

    def _update_action_button(self, action):
        """Affiche ou masque le bouton d'action rapide."""
        if action is None or action.source_id not in self._ACTIONABLE:
            self._action_btn.setVisible(False)
            self._current_action_id = ""
            return
        label = self._ACTIONABLE[action.source_id]
        self._action_btn.setText(label)
        self._action_btn.setToolTip(action.message)
        self._action_btn.setVisible(True)
        self._current_action_id = action.source_id

    def _on_action_btn_clicked(self):
        """Exécute l'action rapide courante."""
        action_id = self._current_action_id
        if action_id == "connect_obs":
            self._open_connection_dialog()
        elif action_id == "load_slides":
            self._open_slide_folder()
        elif action_id == "switch_to_content":
            self.session.layout = LayoutMode.CONTENT_FULL
        elif action_id == "resume_recording":
            self._recording_panel.trigger_pause()
        elif action_id == "start_recording":
            self._recording_panel.trigger_record()

    # -- Persistance géométrie ----------------------------------------------

    def _restore_geometry(self):
        settings = QSettings("OBSpilot", "OBSpilot")
        geo = settings.value("control/geometry")
        if geo:
            self.restoreGeometry(geo)
        state = settings.value("control/windowState")
        if state:
            self.restoreState(state)

    def _save_geometry(self):
        settings = QSettings("OBSpilot", "OBSpilot")
        settings.setValue("control/geometry", self.saveGeometry())
        settings.setValue("control/windowState", self.saveState())

    # -- Persistance préférences utilisateur ---------------------------------

    def _save_preferences(self):
        settings = QSettings("OBSpilot", "OBSpilot")
        # Layout
        settings.setValue("prefs/layout", self.session.layout.name)
        # Source caméra
        camera = self._camera_combo.currentData() or ""
        settings.setValue("prefs/camera_source", camera)
        # Dernier dossier de slides
        if self.slide_deck.folder is not None:
            settings.setValue("prefs/last_slide_folder", str(self.slide_deck.folder))

    def _restore_preferences(self):
        settings = QSettings("OBSpilot", "OBSpilot")
        # Layout
        layout_name = settings.value("prefs/layout", "")
        if layout_name:
            try:
                self.session.layout = LayoutMode[layout_name]
            except KeyError:
                pass
        # Dernier dossier (seulement si aucun contenu déjà chargé)
        if len(self.slide_deck) == 0:
            folder = settings.value("prefs/last_slide_folder", "")
            if folder and Path(folder).is_dir():
                self._open_slide_folder(folder)

    def _save_cues(self):
        """Sauvegarde les cues de l'exposé courant dans la DB."""
        if (self._cue_repo is not None
                and self.slide_deck.is_expose
                and self.slide_deck._expose_id):
            self._cue_repo.save(self.slide_deck._expose_id, self.cue_sheet)

    def closeEvent(self, event):
        self._save_geometry()
        self._save_preferences()
        self._save_cues()
        self._notes_panel.save_all()
        if self.presentation_window:
            self.presentation_window.close()
        super().closeEvent(event)
