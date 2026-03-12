"""Widget d'affichage de slide."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel

from obspilot.models.slide_deck import SlideItem


class SlideWidget(QLabel):
    """Affiche une slide (image) redimensionnée dans la zone disponible."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background-color: black;")
        self._original_pixmap: QPixmap | None = None

    def show_slide(self, slide: SlideItem):
        """Affiche une slide depuis son chemin."""
        pixmap = QPixmap(str(slide.path))
        if pixmap.isNull():
            self.setText("Impossible de charger l'image")
            self._original_pixmap = None
            return
        self._original_pixmap = pixmap
        self._update_scaled()

    def clear_slide(self):
        self._original_pixmap = None
        self.clear()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_scaled()

    def _update_scaled(self):
        if self._original_pixmap and self.width() > 0 and self.height() > 0:
            scaled = self._original_pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.setPixmap(scaled)
