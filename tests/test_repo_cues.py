"""Tests pour CueRepository."""

from obspilot.db.repo_cues import CueRepository
from obspilot.db.repo_exposes import ExposeRepository
from obspilot.services.cues import CueSheet, CueType, SlideCue


def _create_expose(db_conn) -> str:
    """Crée un exposé vide et retourne son id."""
    repo = ExposeRepository(db_conn)
    record = repo.create("Test expose")
    return record.id


class TestCueRepository:

    def test_load_empty(self, db_conn):
        repo = CueRepository(db_conn)
        expose_id = _create_expose(db_conn)
        sheet = repo.load(expose_id)
        assert len(sheet) == 0

    def test_save_and_load(self, db_conn):
        repo = CueRepository(db_conn)
        expose_id = _create_expose(db_conn)

        sheet = CueSheet()
        sheet.add(0, SlideCue(CueType.MARKER, "intro"))
        sheet.add(2, SlideCue(CueType.PAUSE, "questions"))
        sheet.add(2, SlideCue(CueType.CAMERA_TOGGLE, "webcam on"))
        repo.save(expose_id, sheet)

        loaded = repo.load(expose_id)
        assert len(loaded) == 3
        assert loaded.all_indices() == {0, 2}
        assert loaded.get(0)[0].label == "intro"
        assert loaded.get(2)[0].cue_type == CueType.PAUSE
        assert loaded.get(2)[1].cue_type == CueType.CAMERA_TOGGLE

    def test_save_replaces(self, db_conn):
        """Un second save remplace complètement les cues."""
        repo = CueRepository(db_conn)
        expose_id = _create_expose(db_conn)

        sheet1 = CueSheet()
        sheet1.add(0, SlideCue(CueType.MARKER))
        sheet1.add(1, SlideCue(CueType.PAUSE))
        repo.save(expose_id, sheet1)

        sheet2 = CueSheet()
        sheet2.add(3, SlideCue(CueType.LAYOUT_CHANGE, "split"))
        repo.save(expose_id, sheet2)

        loaded = repo.load(expose_id)
        assert len(loaded) == 1
        assert loaded.all_indices() == {3}

    def test_save_empty_clears(self, db_conn):
        repo = CueRepository(db_conn)
        expose_id = _create_expose(db_conn)

        sheet = CueSheet()
        sheet.add(0, SlideCue(CueType.MARKER))
        repo.save(expose_id, sheet)

        repo.save(expose_id, CueSheet())
        loaded = repo.load(expose_id)
        assert len(loaded) == 0

    def test_delete(self, db_conn):
        repo = CueRepository(db_conn)
        expose_id = _create_expose(db_conn)

        sheet = CueSheet()
        sheet.add(0, SlideCue(CueType.MARKER))
        repo.save(expose_id, sheet)

        repo.delete(expose_id)
        loaded = repo.load(expose_id)
        assert len(loaded) == 0

    def test_cascade_on_expose_delete(self, db_conn):
        """Les cues sont supprimés en cascade quand l'exposé est supprimé."""
        cue_repo = CueRepository(db_conn)
        expose_repo = ExposeRepository(db_conn)
        expose_id = _create_expose(db_conn)

        sheet = CueSheet()
        sheet.add(0, SlideCue(CueType.MARKER))
        sheet.add(1, SlideCue(CueType.PAUSE))
        cue_repo.save(expose_id, sheet)

        expose_repo.delete(expose_id)
        loaded = cue_repo.load(expose_id)
        assert len(loaded) == 0

    def test_independent_exposes(self, db_conn):
        """Les cues de deux exposés sont indépendants."""
        repo = CueRepository(db_conn)
        id1 = _create_expose(db_conn)
        id2 = _create_expose(db_conn)

        sheet1 = CueSheet()
        sheet1.add(0, SlideCue(CueType.MARKER, "expose 1"))
        repo.save(id1, sheet1)

        sheet2 = CueSheet()
        sheet2.add(0, SlideCue(CueType.PAUSE, "expose 2"))
        repo.save(id2, sheet2)

        loaded1 = repo.load(id1)
        loaded2 = repo.load(id2)
        assert loaded1.get(0)[0].label == "expose 1"
        assert loaded2.get(0)[0].label == "expose 2"

    def test_label_empty_string(self, db_conn):
        """Un cue sans label est persisté correctement."""
        repo = CueRepository(db_conn)
        expose_id = _create_expose(db_conn)

        sheet = CueSheet()
        sheet.add(0, SlideCue(CueType.MARKER))
        repo.save(expose_id, sheet)

        loaded = repo.load(expose_id)
        assert loaded.get(0)[0].label == ""

    def test_order_preserved(self, db_conn):
        """L'ordre des cues sur une même slide est préservé."""
        repo = CueRepository(db_conn)
        expose_id = _create_expose(db_conn)

        sheet = CueSheet()
        sheet.add(0, SlideCue(CueType.LAYOUT_CHANGE, "premier"))
        sheet.add(0, SlideCue(CueType.CAMERA_TOGGLE, "deuxième"))
        sheet.add(0, SlideCue(CueType.PAUSE, "troisième"))
        repo.save(expose_id, sheet)

        loaded = repo.load(expose_id)
        labels = [c.label for c in loaded.get(0)]
        assert labels == ["premier", "deuxième", "troisième"]
