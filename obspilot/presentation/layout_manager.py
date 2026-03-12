"""Gestionnaire de layout pour la fenêtre présentation."""

from PySide6.QtCore import QObject

from obspilot.models.session import ContentSource, LayoutMode, Session


class LayoutManager(QObject):
    """Positionne les widgets (caméra, slides, navigateur) selon le mode de layout.

    Modes :
    1. Caméra plein écran
    2. Caméra coin + contenu grand
    3. Contenu plein écran
    4. 50/50 (caméra à gauche, contenu à droite)
    """

    CORNER_RATIO = 0.25  # Taille du coin caméra en mode 2

    def __init__(self, presentation_window, session: Session, parent=None):
        super().__init__(parent)
        self._window = presentation_window
        self._session = session
        self._session.layout_changed.connect(lambda _: self.apply_layout())
        self._session.content_source_changed.connect(lambda _: self.apply_layout())
        self._window.set_layout_manager(self)

    def apply_layout(self):
        """Applique le layout courant aux widgets."""
        w = self._window.width()
        h = self._window.height()
        cam = self._window.camera_widget
        slide = self._window.slide_widget
        browser = self._window.browser_widget

        # Déterminer le widget de contenu actif
        if self._session.content_source == ContentSource.SLIDES:
            content = slide
            other = browser
        else:
            content = browser
            other = slide

        # Cacher le widget non-actif
        if other:
            other.hide()

        mode = self._session.layout

        if mode == LayoutMode.CAMERA_FULL:
            if cam:
                cam.setGeometry(0, 0, w, h)
                cam.show()
                cam.raise_()
            if content:
                content.hide()

        elif mode == LayoutMode.CAMERA_CORNER:
            if content:
                content.setGeometry(0, 0, w, h)
                content.show()
            if cam:
                cw = int(w * self.CORNER_RATIO)
                ch = int(h * self.CORNER_RATIO)
                cam.setGeometry(w - cw - 10, h - ch - 10, cw, ch)
                cam.show()
                cam.raise_()

        elif mode == LayoutMode.CONTENT_FULL:
            if content:
                content.setGeometry(0, 0, w, h)
                content.show()
            if cam:
                cam.hide()

        elif mode == LayoutMode.SPLIT_50_50:
            half = w // 2
            if cam:
                cam.setGeometry(0, 0, half, h)
                cam.show()
            if content:
                content.setGeometry(half, 0, w - half, h)
                content.show()
