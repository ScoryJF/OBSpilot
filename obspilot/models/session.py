"""État de session OBSpilot."""

from enum import IntEnum

from PySide6.QtCore import QObject, Signal


class LayoutMode(IntEnum):
    """Les 4 modes de layout de la fenêtre présentation."""

    CAMERA_FULL = 1
    CAMERA_CORNER = 2
    CONTENT_FULL = 3
    SPLIT_50_50 = 4


class ContentSource(IntEnum):
    """Type de contenu affiché dans la zone principale."""

    SLIDES = 0
    BROWSER = 1


class Session(QObject):
    """État global de la session courante, avec signaux Qt."""

    layout_changed = Signal(LayoutMode)
    content_source_changed = Signal(ContentSource)
    slide_changed = Signal(int)
    connection_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._layout = LayoutMode.CONTENT_FULL
        self._content_source = ContentSource.SLIDES
        self._current_slide = 0
        self._connected = False

    @property
    def layout(self) -> LayoutMode:
        return self._layout

    @layout.setter
    def layout(self, value: LayoutMode):
        if self._layout != value:
            self._layout = value
            self.layout_changed.emit(value)

    @property
    def content_source(self) -> ContentSource:
        return self._content_source

    @content_source.setter
    def content_source(self, value: ContentSource):
        if self._content_source != value:
            self._content_source = value
            self.content_source_changed.emit(value)

    @property
    def current_slide(self) -> int:
        return self._current_slide

    @current_slide.setter
    def current_slide(self, value: int):
        if self._current_slide != value:
            self._current_slide = value
            self.slide_changed.emit(value)

    @property
    def connected(self) -> bool:
        return self._connected

    @connected.setter
    def connected(self, value: bool):
        if self._connected != value:
            self._connected = value
            self.connection_changed.emit(value)

