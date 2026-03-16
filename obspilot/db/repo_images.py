"""Repository pour la bibliothèque d'images."""

import shutil
import sqlite3
import uuid
from dataclasses import dataclass
from pathlib import Path

from obspilot.db.connection import get_library_dir


@dataclass
class ImageRecord:
    """Enregistrement d'une image dans la bibliothèque."""

    id: str
    original_name: str
    file_ext: str
    imported_at: str
    width: int | None
    height: int | None

    @property
    def library_path(self) -> Path:
        return get_library_dir() / f"{self.id}{self.file_ext}"


class ImageRepository:
    """Gestion de la bibliothèque d'images."""

    def __init__(self, conn: sqlite3.Connection, library_dir: Path | None = None):
        self._conn = conn
        self._library_dir = library_dir or get_library_dir()

    def import_image(self, source_path: Path, width: int | None = None,
                     height: int | None = None) -> ImageRecord:
        """Importe une image dans la bibliothèque (copie + insert DB)."""
        image_id = str(uuid.uuid4())
        ext = source_path.suffix.lower()
        original_name = source_path.name

        dest = self._library_dir / f"{image_id}{ext}"
        shutil.copy2(str(source_path), str(dest))

        self._conn.execute(
            "INSERT INTO images (id, original_name, file_ext, width, height) "
            "VALUES (?, ?, ?, ?, ?)",
            (image_id, original_name, ext, width, height),
        )
        self._conn.commit()

        row = self._conn.execute("SELECT * FROM images WHERE id = ?", (image_id,)).fetchone()
        return self._row_to_record(row)

    def list_images(self) -> list[ImageRecord]:
        """Liste toutes les images de la bibliothèque."""
        rows = self._conn.execute(
            "SELECT * FROM images ORDER BY imported_at DESC"
        ).fetchall()
        return [self._row_to_record(r) for r in rows]

    def get_image(self, image_id: str) -> ImageRecord | None:
        """Récupère une image par son ID."""
        row = self._conn.execute("SELECT * FROM images WHERE id = ?", (image_id,)).fetchone()
        return self._row_to_record(row) if row else None

    def delete_image(self, image_id: str) -> bool:
        """Supprime une image de la bibliothèque (fichier + DB)."""
        record = self.get_image(image_id)
        if record is None:
            return False

        file_path = self._library_dir / f"{record.id}{record.file_ext}"
        if file_path.exists():
            file_path.unlink()

        self._conn.execute("DELETE FROM images WHERE id = ?", (image_id,))
        self._conn.commit()
        return True

    def import_folder(self, folder: Path) -> list[ImageRecord]:
        """Importe toutes les images d'un dossier."""
        extensions = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}
        records = []
        for f in sorted(folder.iterdir()):
            if f.is_file() and f.suffix.lower() in extensions:
                records.append(self.import_image(f))
        return records

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> ImageRecord:
        return ImageRecord(
            id=row["id"],
            original_name=row["original_name"],
            file_ext=row["file_ext"],
            imported_at=row["imported_at"],
            width=row["width"],
            height=row["height"],
        )
