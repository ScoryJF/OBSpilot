"""Tests pour TimelineBar (multi-sélection, clavier, context menu)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import Qt

from obspilot.controls.timeline_bar import TimelineBar
from obspilot.models.slide_deck import SlideDeck, SlideItem


@pytest.fixture
def mock_deck():
    """SlideDeck factice avec 5 slides."""
    deck = SlideDeck()
    deck.slides = [
        SlideItem(path=Path(f"/tmp/slide_{i}.png"), index=i)
        for i in range(5)
    ]
    return deck


@pytest.fixture
def mock_expose_deck():
    """SlideDeck factice en mode exposé."""
    deck = SlideDeck()
    deck._expose_id = "test-expose-id"
    deck._expose_repo = MagicMock()
    deck.slides = [
        SlideItem(path=Path(f"/tmp/slide_{i}.png"), index=i, image_id=f"img-{i}")
        for i in range(5)
    ]
    return deck


class TestMultiSelection:
    """Tests de multi-sélection dans la timeline."""

    def test_simple_click_selects_one(self, qtbot, mock_deck):
        bar = TimelineBar(mock_deck)
        qtbot.addWidget(bar)
        bar.load_slides()

        # Simuler un clic simple sur l'index 2 (pas de modifiers)
        bar._on_thumb_clicked(2, Qt.KeyboardModifier.NoModifier)

        assert bar.selected_indices == {2}

    def test_ctrl_click_toggles(self, qtbot, mock_deck):
        bar = TimelineBar(mock_deck)
        qtbot.addWidget(bar)
        bar.load_slides()

        ctrl = Qt.KeyboardModifier.ControlModifier
        bar._on_thumb_clicked(1, ctrl)
        bar._on_thumb_clicked(3, ctrl)

        assert bar.selected_indices == {1, 3}

        # Toggle off
        bar._on_thumb_clicked(1, ctrl)
        assert bar.selected_indices == {3}

    def test_shift_click_range(self, qtbot, mock_deck):
        bar = TimelineBar(mock_deck)
        qtbot.addWidget(bar)
        bar.load_slides()

        # Clic simple sur 1 (anchor)
        bar._on_thumb_clicked(1, Qt.KeyboardModifier.NoModifier)
        # Shift+clic sur 4
        bar._on_thumb_clicked(4, Qt.KeyboardModifier.ShiftModifier)

        assert bar.selected_indices == {1, 2, 3, 4}


class TestKeyboardShortcuts:
    """Tests des raccourcis clavier."""

    def test_delete_emits_signal(self, qtbot, mock_expose_deck):
        bar = TimelineBar(mock_expose_deck)
        qtbot.addWidget(bar)
        bar.load_slides()
        bar._selected_indices = {1, 3}

        with qtbot.waitSignal(bar.slides_deleted, timeout=1000) as blocker:
            from PySide6.QtCore import QEvent
            from PySide6.QtGui import QKeyEvent
            event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Delete,
                              Qt.KeyboardModifier.NoModifier)
            bar.keyPressEvent(event)

        assert blocker.args == [[1, 3]]

    def test_ctrl_d_emits_duplicate(self, qtbot, mock_expose_deck):
        bar = TimelineBar(mock_expose_deck)
        qtbot.addWidget(bar)
        bar.load_slides()
        bar._selected_indices = {2}

        with qtbot.waitSignal(bar.slides_duplicated, timeout=1000) as blocker:
            from PySide6.QtCore import QEvent
            from PySide6.QtGui import QKeyEvent
            event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_D,
                              Qt.KeyboardModifier.ControlModifier)
            bar.keyPressEvent(event)

        assert blocker.args == [[2]]


class TestContextMenu:
    """Tests du menu contextuel."""

    def test_no_context_menu_in_folder_mode(self, qtbot, mock_deck):
        """Pas de menu contextuel en mode dossier."""
        bar = TimelineBar(mock_deck)
        qtbot.addWidget(bar)
        bar.load_slides()
        bar._selected_indices = {0}

        # contextMenuEvent ne doit pas crasher en mode dossier
        from PySide6.QtCore import QPoint
        from PySide6.QtGui import QContextMenuEvent
        event = QContextMenuEvent(
            QContextMenuEvent.Reason.Mouse, QPoint(50, 50)
        )
        # Ne doit pas lever d'exception
        bar.contextMenuEvent(event)
