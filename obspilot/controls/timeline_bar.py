"""Barre de timeline avec miniatures de slides."""

from __future__ import annotations

import json

from PySide6.QtCore import QMimeData, Qt, Signal
from PySide6.QtGui import QDrag, QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMenu,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from obspilot.models.slide_deck import SlideDeck
from obspilot.services.cues import CueSheet, CueType, SlideCue, cue_color

THUMB_WIDTH = 120
THUMB_HEIGHT = 68
DRAG_THRESHOLD = 10


class ThumbnailLabel(QLabel):
    """Miniature cliquable d'une slide."""

    clicked = Signal(int, object)  # (index, modifiers)

    def __init__(self, index: int, parent=None):
        super().__init__(parent)
        self.index = index
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(THUMB_WIDTH, THUMB_HEIGHT)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._highlight = "#555"
        self._update_style()
        self._drag_start_pos = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_pos = event.pos()
            self.clicked.emit(self.index, event.modifiers())

    def mouseMoveEvent(self, event):
        if self._drag_start_pos is None:
            return
        if (event.pos() - self._drag_start_pos).manhattanLength() < DRAG_THRESHOLD:
            return
        # Démarrer le drag
        drag = QDrag(self)
        mime = QMimeData()
        # Le TimelineBar parent remplira les indices dans dragEnterEvent
        timeline = self._get_timeline()
        if timeline is None:
            return
        indices = sorted(timeline.selected_indices)
        if self.index not in indices:
            indices = [self.index]
        mime.setData(
            "application/x-obspilot-slides",
            json.dumps(indices).encode(),
        )
        drag.setMimeData(mime)
        # Miniature de drag
        if self.pixmap() and not self.pixmap().isNull():
            drag.setPixmap(self.pixmap().scaled(
                60, 34, Qt.AspectRatioMode.KeepAspectRatio,
            ))
        drag.exec(Qt.DropAction.MoveAction)
        self._drag_start_pos = None

    def _get_timeline(self) -> TimelineBar | None:
        """Remonte jusqu'au TimelineBar parent."""
        widget = self.parent()
        while widget is not None:
            if isinstance(widget, TimelineBar):
                return widget
            widget = widget.parent()
        return None

    def set_highlight(self, color: str):
        """Applique une bordure colorée."""
        self._highlight = color
        self._update_style()

    def set_selected(self, selected: bool):
        """Raccourci rétrocompatible — orange si sélectionné."""
        self._highlight = "#f39c12" if selected else "#555"
        self._update_style()

    def _update_style(self):
        self.setStyleSheet(
            f"border: 2px solid {self._highlight}; background: #222;"
        )


class _DropIndicator(QWidget):
    """Ligne verticale d'insertion visible pendant le drag."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(3)
        self.setStyleSheet("background: #f39c12;")
        self.hide()


class TimelineBar(QScrollArea):
    """Barre horizontale scrollable de miniatures de slides."""

    slide_clicked = Signal(int)
    selection_changed = Signal(list)
    slides_reordered = Signal(list, int)   # (indices, target_pos)
    slides_deleted = Signal(list)          # indices
    slides_duplicated = Signal(list)       # indices
    insert_requested = Signal(int)         # position

    def __init__(self, slide_deck: SlideDeck, cue_sheet: CueSheet | None = None,
                 parent=None):
        super().__init__(parent)
        self._deck = slide_deck
        self._cue_sheet = cue_sheet
        self._thumbnails: list[ThumbnailLabel] = []
        self._cue_indicators: list[QLabel] = []
        self._current = -1
        self._selected_indices: set[int] = set()
        self._anchor_index: int = 0

        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFixedHeight(THUMB_HEIGHT + 30)
        self.setStyleSheet(
            "QScrollArea { background: #1a1a1a; border: none; }"
        )

        self._container = QWidget()
        self._layout = QHBoxLayout(self._container)
        self._layout.setContentsMargins(5, 5, 5, 5)
        self._layout.setSpacing(5)
        self.setWidget(self._container)

        # Drop indicator
        self._drop_indicator = _DropIndicator(self._container)
        self._drop_target_pos = -1

        # Accepter les drops seulement en mode exposé
        self.setAcceptDrops(True)

    @property
    def selected_indices(self) -> set[int]:
        return self._selected_indices

    def load_slides(self):
        """Charge les miniatures depuis le deck."""
        # Nettoyer
        for thumb in self._thumbnails:
            thumb.deleteLater()
        self._thumbnails.clear()
        for ind in self._cue_indicators:
            ind.deleteLater()
        self._cue_indicators.clear()
        self._selected_indices.clear()

        for slide in self._deck.slides:
            # Container vertical pour thumbnail + indicateur cue
            wrapper = QWidget(self._container)
            wrapper_layout = QVBoxLayout(wrapper)  # noqa: F841
            wrapper.layout().setContentsMargins(0, 0, 0, 0)
            wrapper.layout().setSpacing(0)

            thumb = ThumbnailLabel(slide.index, wrapper)
            pixmap = QPixmap(str(slide.path))
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    THUMB_WIDTH, THUMB_HEIGHT,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                thumb.setPixmap(scaled)
            else:
                thumb.setText(f"#{slide.index + 1}")
            thumb.clicked.connect(self._on_thumb_clicked)
            wrapper.layout().addWidget(thumb)

            # Indicateur de cue
            cue_label = QLabel(wrapper)
            cue_label.setFixedHeight(4)
            cue_label.setFixedWidth(THUMB_WIDTH)
            self._apply_cue_style(cue_label, slide.index)
            wrapper.layout().addWidget(cue_label)
            self._cue_indicators.append(cue_label)

            self._layout.addWidget(wrapper)
            self._thumbnails.append(thumb)

        self._layout.addStretch()

    def set_cue_sheet(self, cue_sheet: CueSheet | None):
        """Met à jour le CueSheet et rafraîchit les indicateurs."""
        self._cue_sheet = cue_sheet
        self.refresh_cue_indicators()

    def refresh_cue_indicators(self):
        """Rafraîchit les indicateurs de cues sur toutes les slides."""
        for i, ind in enumerate(self._cue_indicators):
            self._apply_cue_style(ind, i)

    def _apply_cue_style(self, label: QLabel, slide_index: int):
        """Applique le style de l'indicateur de cue."""
        if self._cue_sheet and self._cue_sheet.has_cue(slide_index):
            cues = self._cue_sheet.get(slide_index)
            color = cue_color(cues[0])  # couleur du premier cue
            label.setStyleSheet(f"background: {color}; border: none;")
            # Tooltip avec les repères
            tips = []
            for c in cues:
                from obspilot.services.cues import format_cue
                tips.append(format_cue(c))
            label.setToolTip("\n".join(tips))
        else:
            label.setStyleSheet("background: transparent; border: none;")
            label.setToolTip("")

    def set_current(self, index: int):
        self._current = index
        self._refresh_highlights()
        if 0 <= index < len(self._thumbnails):
            self.ensureWidgetVisible(self._thumbnails[index])

    # -- Multi-sélection ---------------------------------------------------

    def _on_thumb_clicked(self, index: int, modifiers):
        ctrl = bool(modifiers & Qt.KeyboardModifier.ControlModifier)
        shift = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)

        if shift and self._thumbnails:
            # Range select depuis anchor
            lo = min(self._anchor_index, index)
            hi = max(self._anchor_index, index)
            self._selected_indices = set(range(lo, hi + 1))
        elif ctrl:
            # Toggle
            if index in self._selected_indices:
                self._selected_indices.discard(index)
            else:
                self._selected_indices.add(index)
            self._anchor_index = index
        else:
            # Sélection simple
            self._selected_indices = {index}
            self._anchor_index = index

        self._refresh_highlights()
        self.selection_changed.emit(sorted(self._selected_indices))
        self.slide_clicked.emit(index)

    def _next_cue_index(self) -> int | None:
        """Retourne l'index de la prochaine slide avec cue après _current."""
        if self._cue_sheet is None or self._current < 0:
            return None
        for i in range(self._current + 1, len(self._thumbnails)):
            if self._cue_sheet.has_cue(i):
                return i
        return None

    def _refresh_highlights(self):
        next_cue = self._next_cue_index()
        for i, thumb in enumerate(self._thumbnails):
            if i in self._selected_indices:
                thumb.set_highlight("#2196f3")  # bleu multi-sélection
            elif i == self._current:
                thumb.set_highlight("#f39c12")  # orange courant
            elif i == next_cue:
                thumb.set_highlight("#ab47bc")  # violet prochain cue
            else:
                thumb.set_highlight("#555")

    # -- Drag and drop -----------------------------------------------------

    def dragEnterEvent(self, event):
        if not self._deck.is_expose:
            event.ignore()
            return
        if event.mimeData().hasFormat("application/x-obspilot-slides"):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if not event.mimeData().hasFormat("application/x-obspilot-slides"):
            event.ignore()
            return
        event.acceptProposedAction()
        pos = self._container.mapFrom(self, event.position().toPoint())
        target = self._find_drop_index(pos.x())
        self._drop_target_pos = target
        self._show_drop_indicator(target)

    def dragLeaveEvent(self, event):
        self._drop_indicator.hide()
        self._drop_target_pos = -1

    def dropEvent(self, event):
        self._drop_indicator.hide()
        if not event.mimeData().hasFormat("application/x-obspilot-slides"):
            event.ignore()
            return
        data = event.mimeData().data("application/x-obspilot-slides")
        indices = json.loads(bytes(data).decode())
        target = self._drop_target_pos
        if target >= 0 and indices:
            self.slides_reordered.emit(indices, target)
        self._drop_target_pos = -1

    def _find_drop_index(self, x: int) -> int:
        """Trouve l'index d'insertion basé sur la position x dans le container."""
        for i, thumb in enumerate(self._thumbnails):
            mid = thumb.x() + thumb.width() // 2
            if x < mid:
                return i
        return len(self._thumbnails)

    def _show_drop_indicator(self, index: int):
        """Affiche la ligne d'insertion à l'index donné."""
        if not self._thumbnails:
            self._drop_indicator.hide()
            return
        if index < len(self._thumbnails):
            x = self._thumbnails[index].x() - 4
        else:
            last = self._thumbnails[-1]
            x = last.x() + last.width() + 1
        self._drop_indicator.setFixedHeight(THUMB_HEIGHT)
        self._drop_indicator.move(x, self._thumbnails[0].y())
        self._drop_indicator.show()
        self._drop_indicator.raise_()

    # -- Menu contextuel ---------------------------------------------------

    # Libellés du sous-menu "Ajouter un repère"
    _CUE_MENU_ITEMS: list[tuple[CueType, str]] = [
        (CueType.MARKER, "Repère"),
        (CueType.LAYOUT_CHANGE, "Changement de layout"),
        (CueType.CAMERA_TOGGLE, "Caméra on/off"),
        (CueType.PAUSE, "Pause"),
    ]

    def contextMenuEvent(self, event):
        if not self._selected_indices:
            return
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background: #333; color: #ddd; }"
            "QMenu::item:selected { background: #555; }"
        )

        indices = sorted(self._selected_indices)

        # -- Actions exposé (si mode exposé)
        dup_action = del_action = insert_action = None
        if self._deck.is_expose:
            dup_action = menu.addAction("Dupliquer")
            del_action = menu.addAction("Supprimer")
            menu.addSeparator()
            insert_action = menu.addAction("Insérer une slide ici\u2026")
            menu.addSeparator()

        # -- Actions cues
        cue_add_actions: list[tuple[CueType, object]] = []
        if self._cue_sheet is not None:
            cue_menu = menu.addMenu("Ajouter un repère")
            cue_menu.setStyleSheet(
                "QMenu { background: #333; color: #ddd; }"
                "QMenu::item:selected { background: #555; }"
            )
            for cue_type, label in self._CUE_MENU_ITEMS:
                act = cue_menu.addAction(label)
                cue_add_actions.append((cue_type, act))

            # Supprimer les repères (seulement si au moins une slide a des cues)
            has_cues = any(self._cue_sheet.has_cue(i) for i in indices)
            clear_cue_action = None
            if has_cues:
                clear_cue_action = menu.addAction("Supprimer les repères")
        else:
            clear_cue_action = None

        action = menu.exec(event.globalPos())
        if action is None:
            return

        # Dispatch exposé
        if action == dup_action:
            self.slides_duplicated.emit(indices)
        elif action == del_action:
            self.slides_deleted.emit(indices)
        elif action == insert_action:
            self.insert_requested.emit(indices[-1] + 1)
        elif action == clear_cue_action and clear_cue_action is not None:
            for i in indices:
                self._cue_sheet.clear_slide(i)
            self.refresh_cue_indicators()
        else:
            # Dispatch ajout de cue
            for cue_type, cue_act in cue_add_actions:
                if action == cue_act:
                    for i in indices:
                        self._cue_sheet.add(i, SlideCue(cue_type))
                    self.refresh_cue_indicators()
                    break

    # -- Raccourcis clavier ------------------------------------------------

    def keyPressEvent(self, event):
        if not self._deck.is_expose or not self._selected_indices:
            super().keyPressEvent(event)
            return

        indices = sorted(self._selected_indices)
        key = event.key()
        modifiers = event.modifiers()

        if key == Qt.Key.Key_Delete:
            self.slides_deleted.emit(indices)
            return
        if (modifiers == Qt.KeyboardModifier.ControlModifier
                and key == Qt.Key.Key_D):
            self.slides_duplicated.emit(indices)
            return
        super().keyPressEvent(event)
