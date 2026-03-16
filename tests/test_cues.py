"""Tests pour obspilot.services.cues."""

from obspilot.services.cues import (
    CueSheet,
    CueType,
    SlideCue,
    cue_color,
    cue_icon,
    cue_label,
    format_cue,
    format_driving_notes,
    format_slide_cues,
)


# --- Tests SlideCue --------------------------------------------------------

class TestSlideCue:

    def test_frozen(self):
        cue = SlideCue(CueType.MARKER, "test")
        try:
            cue.label = "x"
            assert False, "Should have raised"
        except AttributeError:
            pass

    def test_defaults(self):
        cue = SlideCue(CueType.PAUSE)
        assert cue.label == ""
        assert cue.cue_type == CueType.PAUSE

    def test_equality(self):
        a = SlideCue(CueType.MARKER, "intro")
        b = SlideCue(CueType.MARKER, "intro")
        assert a == b

    def test_inequality(self):
        a = SlideCue(CueType.MARKER, "intro")
        b = SlideCue(CueType.PAUSE, "intro")
        assert a != b


# --- Tests cue_color / cue_icon / format_cue ------------------------------

class TestCueDisplay:

    def test_color_all_types(self):
        for ct in CueType:
            color = cue_color(SlideCue(ct))
            assert color.startswith("#")

    def test_icon_all_types(self):
        for ct in CueType:
            icon = cue_icon(SlideCue(ct))
            assert len(icon) > 0

    def test_format_with_label(self):
        cue = SlideCue(CueType.PAUSE, "Questions du public")
        text = format_cue(cue)
        assert "Questions du public" in text

    def test_format_without_label(self):
        cue = SlideCue(CueType.MARKER)
        text = format_cue(cue)
        assert "Repère" in text


# --- Tests format_slide_cues -----------------------------------------------

class TestFormatSlideCues:

    def test_empty_list(self):
        assert format_slide_cues([]) == ""

    def test_single_cue_with_index(self):
        cues = [SlideCue(CueType.PAUSE, "Questions")]
        text = format_slide_cues(cues, slide_index=2)
        assert "slide 3" in text
        assert "Questions" in text

    def test_single_cue_no_index(self):
        cues = [SlideCue(CueType.MARKER, "intro")]
        text = format_slide_cues(cues)
        assert "Repères" in text
        assert "intro" in text

    def test_multiple_cues(self):
        cues = [
            SlideCue(CueType.LAYOUT_CHANGE, "split"),
            SlideCue(CueType.CAMERA_TOGGLE, "caméra on"),
        ]
        text = format_slide_cues(cues, slide_index=0)
        assert "split" in text
        assert "caméra on" in text

    def test_cue_label_with_label(self):
        cue = SlideCue(CueType.MARKER, "Mon repère")
        assert cue_label(cue) == "Mon repère"

    def test_cue_label_default(self):
        assert cue_label(SlideCue(CueType.MARKER)) == "Repère"
        assert cue_label(SlideCue(CueType.LAYOUT_CHANGE)) == "Changer le layout"
        assert cue_label(SlideCue(CueType.CAMERA_TOGGLE)) == "Basculer la caméra"
        assert cue_label(SlideCue(CueType.PAUSE)) == "Marquer une pause"

    def test_anticipation_next_slide(self):
        """CueSheet + format_slide_cues permettent l'anticipation."""
        sheet = CueSheet()
        sheet.add(0, SlideCue(CueType.MARKER, "intro"))
        sheet.add(1, SlideCue(CueType.LAYOUT_CHANGE, "passer en split"))
        # Simuler : slide courante = 0, slide suivante = 1
        current_cues = sheet.get(0)
        next_cues = sheet.get(1)
        assert format_slide_cues(current_cues, 0) != ""
        assert "split" in format_slide_cues(next_cues, 1)
        # Pas de cue sur slide 2
        assert format_slide_cues(sheet.get(2), 2) == ""

    def test_no_anticipation_on_last_slide(self):
        """Pas de cue suivante si on est sur la dernière slide."""
        sheet = CueSheet()
        sheet.add(4, SlideCue(CueType.PAUSE))
        total_slides = 5
        current = 4
        next_idx = current + 1
        # next_idx >= total_slides → pas d'anticipation
        assert next_idx >= total_slides
        assert sheet.get(next_idx) == []


# --- Tests format_driving_notes -------------------------------------------

class TestFormatDrivingNotes:

    def test_empty(self):
        assert format_driving_notes([], []) == ""

    def test_current_only(self):
        cues = [SlideCue(CueType.PAUSE, "Questions")]
        text = format_driving_notes(cues, current_index=2)
        assert "Notes de conduite (slide 3)" in text
        assert "Questions" in text

    def test_next_only(self):
        text = format_driving_notes([], [SlideCue(CueType.LAYOUT_CHANGE)], next_index=3)
        assert "Slide suivante (4)" in text
        assert "Changer le layout" in text

    def test_both_current_and_next(self):
        current = [SlideCue(CueType.MARKER, "Début")]
        nxt = [SlideCue(CueType.CAMERA_TOGGLE, "Activer webcam")]
        text = format_driving_notes(current, nxt, current_index=0, next_index=1)
        assert "Notes de conduite (slide 1)" in text
        assert "Début" in text
        assert "Slide suivante (2)" in text
        assert "Activer webcam" in text

    def test_default_labels_in_notes(self):
        """Les cues sans label affichent le libellé par défaut."""
        cues = [SlideCue(CueType.PAUSE)]
        text = format_driving_notes(cues, current_index=0)
        assert "Marquer une pause" in text

    def test_no_index(self):
        cues = [SlideCue(CueType.MARKER)]
        text = format_driving_notes(cues)
        assert "Notes de conduite" in text
        assert "slide" not in text.split("\n")[0]  # Pas de numéro

    def test_next_none(self):
        """next_cues=None ne crashe pas."""
        cues = [SlideCue(CueType.MARKER)]
        text = format_driving_notes(cues, None)
        assert "Notes de conduite" in text
        assert "Suivante" not in text


# --- Tests CueSheet -------------------------------------------------------

class TestCueSheet:

    def test_empty(self):
        sheet = CueSheet()
        assert len(sheet) == 0
        assert sheet.get(0) == []
        assert not sheet.has_cue(0)
        assert sheet.all_indices() == set()

    def test_add_and_get(self):
        sheet = CueSheet()
        cue = SlideCue(CueType.MARKER, "intro")
        sheet.add(0, cue)
        assert sheet.has_cue(0)
        assert len(sheet) == 1
        assert sheet.get(0) == [cue]

    def test_multiple_cues_per_slide(self):
        sheet = CueSheet()
        c1 = SlideCue(CueType.MARKER, "début")
        c2 = SlideCue(CueType.CAMERA_TOGGLE, "caméra on")
        sheet.add(0, c1)
        sheet.add(0, c2)
        assert len(sheet) == 2
        assert len(sheet.get(0)) == 2

    def test_multiple_slides(self):
        sheet = CueSheet()
        sheet.add(0, SlideCue(CueType.MARKER))
        sheet.add(3, SlideCue(CueType.PAUSE))
        sheet.add(5, SlideCue(CueType.LAYOUT_CHANGE))
        assert sheet.all_indices() == {0, 3, 5}
        assert len(sheet) == 3

    def test_remove(self):
        sheet = CueSheet()
        cue = SlideCue(CueType.MARKER, "test")
        sheet.add(0, cue)
        assert sheet.remove(0, cue) is True
        assert not sheet.has_cue(0)
        assert len(sheet) == 0

    def test_remove_not_found(self):
        sheet = CueSheet()
        cue = SlideCue(CueType.MARKER)
        assert sheet.remove(0, cue) is False

    def test_remove_wrong_slide(self):
        sheet = CueSheet()
        cue = SlideCue(CueType.MARKER)
        sheet.add(0, cue)
        assert sheet.remove(1, cue) is False

    def test_remove_keeps_others(self):
        sheet = CueSheet()
        c1 = SlideCue(CueType.MARKER, "a")
        c2 = SlideCue(CueType.PAUSE, "b")
        sheet.add(0, c1)
        sheet.add(0, c2)
        sheet.remove(0, c1)
        assert sheet.get(0) == [c2]

    def test_clear_slide(self):
        sheet = CueSheet()
        sheet.add(0, SlideCue(CueType.MARKER))
        sheet.add(0, SlideCue(CueType.PAUSE))
        sheet.add(1, SlideCue(CueType.MARKER))
        sheet.clear_slide(0)
        assert not sheet.has_cue(0)
        assert sheet.has_cue(1)

    def test_clear_all(self):
        sheet = CueSheet()
        sheet.add(0, SlideCue(CueType.MARKER))
        sheet.add(1, SlideCue(CueType.PAUSE))
        sheet.clear_all()
        assert len(sheet) == 0

    def test_get_returns_copy(self):
        sheet = CueSheet()
        cue = SlideCue(CueType.MARKER)
        sheet.add(0, cue)
        result = sheet.get(0)
        result.clear()
        assert sheet.has_cue(0)  # original inchangé


# --- Tests sérialisation --------------------------------------------------

class TestCueSheetSerialization:

    def test_to_dict_empty(self):
        assert CueSheet().to_dict() == {}

    def test_roundtrip(self):
        sheet = CueSheet()
        sheet.add(0, SlideCue(CueType.MARKER, "intro"))
        sheet.add(0, SlideCue(CueType.CAMERA_TOGGLE, "caméra"))
        sheet.add(3, SlideCue(CueType.PAUSE, "questions"))

        data = sheet.to_dict()
        restored = CueSheet.from_dict(data)

        assert len(restored) == 3
        assert restored.all_indices() == {0, 3}
        assert restored.get(0)[0].label == "intro"
        assert restored.get(3)[0].cue_type == CueType.PAUSE

    def test_from_dict_missing_label(self):
        data = {"0": [{"type": "marker"}]}
        sheet = CueSheet.from_dict(data)
        assert sheet.get(0)[0].label == ""

    def test_to_dict_structure(self):
        sheet = CueSheet()
        sheet.add(2, SlideCue(CueType.LAYOUT_CHANGE, "split"))
        data = sheet.to_dict()
        assert "2" in data
        assert data["2"][0]["type"] == "layout"
        assert data["2"][0]["label"] == "split"
