"""Gestionnaire de contenu pour la fenêtre présentation.

La fenêtre PresentationWindow contient uniquement le contenu (slides/navigateur).
C'est un outil de contrôle capturé par OBS comme source principale.

La composition avec la caméra est gérée au niveau de la scène OBS
par obs_composition — pas dans cette fenêtre.
"""

from PySide6.QtCore import QObject

from obspilot.models.session import ContentSource, Session


class LayoutManager(QObject):
    """Gère le widget de contenu actif dans la fenêtre présentation.

    Responsabilité unique : afficher en plein écran le bon widget
    (slides ou navigateur) selon la source de contenu active.

    La caméra n'est pas gérée ici — elle est un item de scène OBS
    piloté par obs_composition.
    """

    def __init__(self, presentation_window, session: Session, parent=None):
        super().__init__(parent)
        self._window = presentation_window
        self._session = session
        self._session.content_source_changed.connect(lambda _: self.apply_layout())
        self._window.set_layout_manager(self)

    def apply_layout(self):
        """Affiche le widget de contenu actif en plein écran."""
        w = self._window.width()
        h = self._window.height()
        slide = self._window.slide_widget
        browser = self._window.browser_widget

        if self._session.content_source == ContentSource.SLIDES:
            content = slide
            other = browser
        else:
            content = browser
            other = slide

        if other:
            other.hide()

        if content:
            content.setGeometry(0, 0, w, h)
            content.show()
