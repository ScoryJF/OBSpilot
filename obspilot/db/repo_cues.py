"""Repository pour les repères de présentation (cues)."""

import sqlite3

from obspilot.services.cues import CueSheet, CueType, SlideCue


class CueRepository:
    """Gestion des cues associés à un exposé."""

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    def load(self, expose_id: str) -> CueSheet:
        """Charge tous les cues d'un exposé dans un CueSheet."""
        rows = self._conn.execute(
            "SELECT slide_position, cue_type, label FROM expose_cues "
            "WHERE expose_id = ? ORDER BY slide_position, rowid",
            (expose_id,),
        ).fetchall()

        sheet = CueSheet()
        for row in rows:
            cue_type = CueType(row["cue_type"])
            sheet.add(row["slide_position"], SlideCue(cue_type, row["label"] or ""))
        return sheet

    def save(self, expose_id: str, sheet: CueSheet):
        """Sauvegarde un CueSheet complet (remplace les cues existants)."""
        self._conn.execute(
            "DELETE FROM expose_cues WHERE expose_id = ?",
            (expose_id,),
        )
        for idx in sorted(sheet.all_indices()):
            for cue in sheet.get(idx):
                self._conn.execute(
                    "INSERT INTO expose_cues (expose_id, slide_position, cue_type, label) "
                    "VALUES (?, ?, ?, ?)",
                    (expose_id, idx, cue.cue_type.value, cue.label),
                )
        self._conn.commit()

    def delete(self, expose_id: str):
        """Supprime tous les cues d'un exposé."""
        self._conn.execute(
            "DELETE FROM expose_cues WHERE expose_id = ?",
            (expose_id,),
        )
        self._conn.commit()
