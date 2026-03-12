"""Fenêtre de présentation (frameless) — capturée par OBS.

Déplaçable par drag n'importe où, redimensionnable par les bords/coins.
"""

from PySide6.QtCore import QPoint, QRect, QSettings, QSize, Qt
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QWidget

from obspilot.models.session import Session

_EDGE = 6  # zone de grip en pixels sur chaque bord


def _edge_flags(pos: QPoint, rect: QRect) -> int:
    """Retourne un masque de bords sous le curseur (haut/bas/gauche/droite)."""
    flags = 0
    if pos.x() <= _EDGE:
        flags |= 1  # left
    if pos.x() >= rect.width() - _EDGE:
        flags |= 2  # right
    if pos.y() <= _EDGE:
        flags |= 4  # top
    if pos.y() >= rect.height() - _EDGE:
        flags |= 8  # bottom
    return flags


_CURSOR_MAP = {
    1: Qt.CursorShape.SizeHorCursor,     # left
    2: Qt.CursorShape.SizeHorCursor,     # right
    4: Qt.CursorShape.SizeVerCursor,     # top
    8: Qt.CursorShape.SizeVerCursor,     # bottom
    5: Qt.CursorShape.SizeFDiagCursor,   # top-left
    6: Qt.CursorShape.SizeBDiagCursor,   # top-right
    9: Qt.CursorShape.SizeBDiagCursor,   # bottom-left
    10: Qt.CursorShape.SizeFDiagCursor,  # bottom-right
}


class PresentationWindow(QWidget):
    """Fenêtre sans bordure contenant le contenu visible capturé par OBS.

    Titre fixe "OBSpilot Presentation" pour la capture par Window Capture OBS.
    Déplaçable par clic-drag, redimensionnable par les bords.
    """

    MIN_SIZE = QSize(320, 180)

    def __init__(self, session: Session, parent=None):
        super().__init__(parent)
        self.session = session
        self.setWindowTitle("OBSpilot Presentation")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.resize(1280, 720)
        self.setMinimumSize(self.MIN_SIZE)
        self.setStyleSheet("background-color: black;")
        self.setMouseTracking(True)

        self._camera_widget = None
        self._slide_widget = None
        self._browser_widget = None
        self._layout_manager = None

        self._restore_geometry()

        # État drag / resize
        self._dragging = False
        self._resizing = False
        self._drag_origin = QPoint()
        self._resize_edge = 0
        self._resize_origin_geo = QRect()

    def set_camera_widget(self, widget):
        self._camera_widget = widget
        widget.setParent(self)

    def set_slide_widget(self, widget):
        self._slide_widget = widget
        widget.setParent(self)

    def set_browser_widget(self, widget):
        self._browser_widget = widget
        widget.setParent(self)

    def set_layout_manager(self, manager):
        self._layout_manager = manager

    @property
    def camera_widget(self):
        return self._camera_widget

    @property
    def slide_widget(self):
        return self._slide_widget

    @property
    def browser_widget(self):
        return self._browser_widget

    # -- Resize / Move -----------------------------------------------------

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or self.isFullScreen():
            super().mousePressEvent(event)
            return

        edge = _edge_flags(event.pos(), self.rect())
        if edge:
            self._resizing = True
            self._resize_edge = edge
            self._drag_origin = event.globalPosition().toPoint()
            self._resize_origin_geo = self.geometry()
        else:
            self._dragging = True
            self._drag_origin = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self.isFullScreen():
            super().mouseMoveEvent(event)
            return

        if self._resizing:
            self._perform_resize(event.globalPosition().toPoint())
            return

        if self._dragging:
            self.move(event.globalPosition().toPoint() - self._drag_origin)
            return

        # Changer le curseur au survol des bords
        edge = _edge_flags(event.pos(), self.rect())
        cursor = _CURSOR_MAP.get(edge)
        if cursor:
            self.setCursor(QCursor(cursor))
        else:
            self.unsetCursor()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            self._resizing = False
        super().mouseReleaseEvent(event)

    def _perform_resize(self, global_pos: QPoint):
        """Redimensionne la fenêtre selon le bord accroché."""
        dx = global_pos.x() - self._drag_origin.x()
        dy = global_pos.y() - self._drag_origin.y()
        geo = QRect(self._resize_origin_geo)
        min_w, min_h = self.MIN_SIZE.width(), self.MIN_SIZE.height()

        if self._resize_edge & 1:  # left
            new_left = geo.left() + dx
            if geo.right() - new_left + 1 >= min_w:
                geo.setLeft(new_left)
        if self._resize_edge & 2:  # right
            geo.setRight(geo.right() + dx)
        if self._resize_edge & 4:  # top
            new_top = geo.top() + dy
            if geo.bottom() - new_top + 1 >= min_h:
                geo.setTop(new_top)
        if self._resize_edge & 8:  # bottom
            geo.setBottom(geo.bottom() + dy)

        if geo.width() >= min_w and geo.height() >= min_h:
            self.setGeometry(geo)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._layout_manager:
            self._layout_manager.apply_layout()

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    # -- Persistance géométrie ----------------------------------------------

    def _restore_geometry(self):
        settings = QSettings("OBSpilot", "OBSpilot")
        geo = settings.value("presentation/geometry")
        if geo:
            self.restoreGeometry(geo)

    def _save_geometry(self):
        settings = QSettings("OBSpilot", "OBSpilot")
        settings.setValue("presentation/geometry", self.saveGeometry())

    def closeEvent(self, event):
        self._save_geometry()
        super().closeEvent(event)
