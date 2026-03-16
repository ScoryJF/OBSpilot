"""Panneau de notes par slide."""

from PySide6.QtWidgets import QLabel, QTextEdit, QVBoxLayout, QWidget

from obspilot.models.slide_deck import SlideDeck


class NotesPanel(QWidget):
    """Éditeur de notes associées à la slide courante."""

    def __init__(self, slide_deck: SlideDeck, parent=None):
        super().__init__(parent)
        self._deck = slide_deck
        self._current_index = -1

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        self._label = QLabel("Notes")
        self._label.setStyleSheet("color: white; font-weight: bold;")
        layout.addWidget(self._label)

        self._editor = QTextEdit()
        self._editor.setStyleSheet(
            "QTextEdit { background: #2a2a2a; color: #ddd; border: 1px solid #555; }"
        )
        self._editor.setPlaceholderText("Notes pour cette slide...")
        self._editor.textChanged.connect(self._on_text_changed)
        layout.addWidget(self._editor)

    def set_slide(self, index: int):
        """Change la slide courante et affiche ses notes."""
        self._save_current()
        self._current_index = index
        note = self._deck.get_note(index)
        self._editor.blockSignals(True)
        self._editor.setPlainText(note)
        self._editor.blockSignals(False)
        self._label.setText(f"Notes — Slide {index + 1}")

    def _on_text_changed(self):
        if self._current_index >= 0:
            self._deck.set_note(self._current_index, self._editor.toPlainText())

    def _save_current(self):
        if self._current_index >= 0:
            self._deck.set_note(self._current_index, self._editor.toPlainText())

    def save_all(self):
        self._save_current()
        self._deck.save_notes()

    @property
    def editor(self) -> QTextEdit:
        return self._editor
