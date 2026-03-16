"""Sélecteur de layout avec 4 boutons."""

from PySide6.QtWidgets import QHBoxLayout, QPushButton, QWidget

from obspilot.models.session import LayoutMode, Session

_LAYOUT_LABELS = {
    LayoutMode.CAMERA_FULL: "📷 Caméra",
    LayoutMode.CAMERA_CORNER: "🔲 Coin",
    LayoutMode.CONTENT_FULL: "📄 Contenu",
    LayoutMode.SPLIT_50_50: "⬛ 50/50",
}


class LayoutSelector(QWidget):
    """4 boutons pour basculer entre les modes de layout."""

    def __init__(self, session: Session, parent=None):
        super().__init__(parent)
        self._session = session
        self._buttons: dict[LayoutMode, QPushButton] = {}

        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(4)

        for mode in LayoutMode:
            btn = QPushButton(_LAYOUT_LABELS[mode])
            btn.setCheckable(True)
            btn.setStyleSheet("""
                QPushButton {
                    background: #3a3a3a; color: #ccc; border: none;
                    padding: 6px 10px; font-size: 12px;
                }
                QPushButton:checked { background: #2196f3; color: white; }
                QPushButton:hover { background: #4a4a4a; }
            """)
            btn.clicked.connect(lambda checked, m=mode: self._on_click(m))
            layout.addWidget(btn)
            self._buttons[mode] = btn

        self._session.layout_changed.connect(self._update_selection)
        self._update_selection(self._session.layout)

    def _on_click(self, mode: LayoutMode):
        self._session.layout = mode

    def _update_selection(self, current: LayoutMode):
        for mode, btn in self._buttons.items():
            btn.setChecked(mode == current)
