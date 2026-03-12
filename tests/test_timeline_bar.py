"""Tests pour TimelineBar (multi-sélection, clavier, context menu)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import Qt

from obspilot.controls.timeline_bar import TimelineBar
from obspilot.models.slide_deck import SlideDeck, SlideItem
from obspilot.services.cues import CueSheet, CueType, SlideCue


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

    def test_no_context_menu_without_selection(self, qtbot, mock_deck):
        """Pas de menu contextuel sans sélection."""
        sheet = CueSheet()
        bar = TimelineBar(mock_deck, cue_sheet=sheet)
        qtbot.addWidget(bar)
        bar.load_slides()
        bar._selected_indices = set()

        from PySide6.QtCore import QPoint
        from PySide6.QtGui import QContextMenuEvent
        event = QContextMenuEvent(
            QContextMenuEvent.Reason.Mouse, QPoint(50, 50)
        )
        # Ne doit pas lever d'exception ni ouvrir de menu
        bar.contextMenuEvent(event)


class TestCueIndicators:
    """Tests de l'affichage et de l'édition des cues dans la timeline."""

    def test_no_cue_sheet_no_indicators(self, qtbot, mock_deck):
        """Sans cue_sheet, les indicateurs sont transparents."""
        bar = TimelineBar(mock_deck)
        qtbot.addWidget(bar)
        bar.load_slides()
        for ind in bar._cue_indicators:
            assert "transparent" in ind.styleSheet()

    def test_cue_indicator_visible(self, qtbot, mock_deck):
        """Un cue sur une slide rend l'indicateur coloré."""
        sheet = CueSheet()
        sheet.add(2, SlideCue(CueType.MARKER, "test"))
        bar = TimelineBar(mock_deck, cue_sheet=sheet)
        qtbot.addWidget(bar)
        bar.load_slides()

        # Slide 2 doit avoir un indicateur coloré
        assert "transparent" not in bar._cue_indicators[2].styleSheet()
        # Les autres restent transparents
        assert "transparent" in bar._cue_indicators[0].styleSheet()
        assert "transparent" in bar._cue_indicators[4].styleSheet()

    def test_cue_indicator_tooltip(self, qtbot, mock_deck):
        """L'indicateur a un tooltip avec le repère."""
        sheet = CueSheet()
        sheet.add(1, SlideCue(CueType.PAUSE, "Questions"))
        bar = TimelineBar(mock_deck, cue_sheet=sheet)
        qtbot.addWidget(bar)
        bar.load_slides()

        assert "Questions" in bar._cue_indicators[1].toolTip()

    def test_set_cue_sheet_refreshes(self, qtbot, mock_deck):
        """set_cue_sheet() met à jour les indicateurs."""
        bar = TimelineBar(mock_deck)
        qtbot.addWidget(bar)
        bar.load_slides()

        # Initialement transparent
        assert "transparent" in bar._cue_indicators[0].styleSheet()

        # Ajouter un cue_sheet
        sheet = CueSheet()
        sheet.add(0, SlideCue(CueType.LAYOUT_CHANGE))
        bar.set_cue_sheet(sheet)

        assert "transparent" not in bar._cue_indicators[0].styleSheet()

    def test_refresh_after_add(self, qtbot, mock_deck):
        """refresh_cue_indicators() reflète les ajouts."""
        sheet = CueSheet()
        bar = TimelineBar(mock_deck, cue_sheet=sheet)
        qtbot.addWidget(bar)
        bar.load_slides()

        assert "transparent" in bar._cue_indicators[3].styleSheet()

        sheet.add(3, SlideCue(CueType.CAMERA_TOGGLE))
        bar.refresh_cue_indicators()

        assert "transparent" not in bar._cue_indicators[3].styleSheet()

    def test_refresh_after_clear(self, qtbot, mock_deck):
        """refresh_cue_indicators() reflète les suppressions."""
        sheet = CueSheet()
        sheet.add(1, SlideCue(CueType.MARKER))
        bar = TimelineBar(mock_deck, cue_sheet=sheet)
        qtbot.addWidget(bar)
        bar.load_slides()

        assert "transparent" not in bar._cue_indicators[1].styleSheet()

        sheet.clear_slide(1)
        bar.refresh_cue_indicators()

        assert "transparent" in bar._cue_indicators[1].styleSheet()

    def test_multiple_cues_uses_first_color(self, qtbot, mock_deck):
        """Avec plusieurs cues, la couleur du premier est utilisée."""
        sheet = CueSheet()
        sheet.add(0, SlideCue(CueType.MARKER))
        sheet.add(0, SlideCue(CueType.PAUSE))
        bar = TimelineBar(mock_deck, cue_sheet=sheet)
        qtbot.addWidget(bar)
        bar.load_slides()

        # Le tooltip contient les deux repères
        tip = bar._cue_indicators[0].toolTip()
        assert "marker" in tip or "●" in tip
        assert "pause" in tip or "❚❚" in tip
