"""Repository pour les exposés (groupes ordonnés d'images)."""

import sqlite3
import uuid
from dataclasses import dataclass, field


@dataclass
class ExposeRecord:
    """Enregistrement d'un exposé."""

    id: str
    name: str
    created_at: str
    updated_at: str


@dataclass
class ExposeImageRecord:
    """Une image positionnée dans un exposé."""

    image_id: str
    position: int
    note: str = ""


@dataclass
class ExposeDetail:
    """Exposé complet avec ses images ordonnées."""

    id: str
    name: str
    created_at: str
    updated_at: str
    images: list[ExposeImageRecord] = field(default_factory=list)


class ExposeRepository:
    """Gestion des exposés."""

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    def create(self, name: str) -> ExposeRecord:
        """Crée un nouvel exposé vide."""
        expose_id = str(uuid.uuid4())
        self._conn.execute(
            "INSERT INTO exposes (id, name) VALUES (?, ?)",
            (expose_id, name),
        )
        self._conn.commit()
        return self._get_record(expose_id)

    def list_exposes(self) -> list[ExposeRecord]:
        """Liste tous les exposés."""
        rows = self._conn.execute(
            "SELECT * FROM exposes ORDER BY updated_at DESC"
        ).fetchall()
        return [
            ExposeRecord(id=r["id"], name=r["name"],
                         created_at=r["created_at"], updated_at=r["updated_at"])
            for r in rows
        ]

    def get_detail(self, expose_id: str) -> ExposeDetail | None:
        """Récupère un exposé avec toutes ses images ordonnées."""
        row = self._conn.execute(
            "SELECT * FROM exposes WHERE id = ?", (expose_id,)
        ).fetchone()
        if row is None:
            return None

        image_rows = self._conn.execute(
            "SELECT image_id, position, note FROM expose_images "
            "WHERE expose_id = ? ORDER BY position",
            (expose_id,),
        ).fetchall()

        images = [
            ExposeImageRecord(image_id=r["image_id"], position=r["position"], note=r["note"] or "")
            for r in image_rows
        ]
        return ExposeDetail(
            id=row["id"], name=row["name"],
            created_at=row["created_at"], updated_at=row["updated_at"],
            images=images,
        )

    def add_image(self, expose_id: str, image_id: str, position: int, note: str = ""):
        """Ajoute une image à un exposé à la position donnée."""
        self._conn.execute(
            "INSERT INTO expose_images (expose_id, image_id, position, note) "
            "VALUES (?, ?, ?, ?)",
            (expose_id, image_id, position, note),
        )
        self._touch_updated(expose_id)
        self._conn.commit()

    def remove_image(self, expose_id: str, image_id: str, position: int):
        """Retire une image d'un exposé."""
        self._conn.execute(
            "DELETE FROM expose_images WHERE expose_id = ? AND image_id = ? AND position = ?",
            (expose_id, image_id, position),
        )
        self._touch_updated(expose_id)
        self._conn.commit()

    def update_note(self, expose_id: str, image_id: str, position: int, note: str):
        """Met à jour la note d'une image dans un exposé."""
        self._conn.execute(
            "UPDATE expose_images SET note = ? "
            "WHERE expose_id = ? AND image_id = ? AND position = ?",
            (note, expose_id, image_id, position),
        )
        self._touch_updated(expose_id)
        self._conn.commit()

    def rename(self, expose_id: str, new_name: str):
        """Renomme un exposé."""
        self._conn.execute(
            "UPDATE exposes SET name = ? WHERE id = ?",
            (new_name, expose_id),
        )
        self._touch_updated(expose_id)
        self._conn.commit()

    def delete(self, expose_id: str) -> bool:
        """Supprime un exposé (cascade sur expose_images)."""
        cursor = self._conn.execute(
            "DELETE FROM exposes WHERE id = ?", (expose_id,)
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def create_from_images(self, name: str, image_ids: list[str]) -> ExposeRecord:
        """Crée un exposé à partir d'une liste ordonnée d'IDs d'images."""
        record = self.create(name)
        for position, image_id in enumerate(image_ids):
            self._conn.execute(
                "INSERT INTO expose_images (expose_id, image_id, position) VALUES (?, ?, ?)",
                (record.id, image_id, position),
            )
        self._conn.commit()
        return record

    def _get_record(self, expose_id: str) -> ExposeRecord:
        row = self._conn.execute(
            "SELECT * FROM exposes WHERE id = ?", (expose_id,)
        ).fetchone()
        return ExposeRecord(
            id=row["id"], name=row["name"],
            created_at=row["created_at"], updated_at=row["updated_at"],
        )

    def reorder_images(self, expose_id: str,
                       positions: list[tuple[str, int, int]]):
        """Réordonne les images d'un exposé.

        positions: liste de (image_id, old_position, new_position).
        Technique 2 passes avec positions négatives temporaires pour éviter
        les conflits de contrainte unique (expose_id, image_id, position).
        """
        # Passe 1 : positions négatives temporaires
        for image_id, old_pos, new_pos in positions:
            self._conn.execute(
                "UPDATE expose_images SET position = ? "
                "WHERE expose_id = ? AND image_id = ? AND position = ?",
                (-(new_pos + 1), expose_id, image_id, old_pos),
            )
        # Passe 2 : rétablir les positions positives
        self._conn.execute(
            "UPDATE expose_images SET position = -(position + 1) "
            "WHERE expose_id = ? AND position < 0",
            (expose_id,),
        )
        self._touch_updated(expose_id)
        self._conn.commit()

    def remove_images_and_compact(self, expose_id: str,
                                  items: list[tuple[str, int]]):
        """Supprime des images et renumérotation contiguë 0-based.

        items: liste de (image_id, position) à supprimer.
        """
        for image_id, position in items:
            self._conn.execute(
                "DELETE FROM expose_images "
                "WHERE expose_id = ? AND image_id = ? AND position = ?",
                (expose_id, image_id, position),
            )
        # Renumérotation contiguë 0-based
        rows = self._conn.execute(
            "SELECT rowid, image_id, position FROM expose_images "
            "WHERE expose_id = ? ORDER BY position",
            (expose_id,),
        ).fetchall()
        # Passe 1 : négatif
        for new_pos, row in enumerate(rows):
            self._conn.execute(
                "UPDATE expose_images SET position = ? WHERE rowid = ?",
                (-(new_pos + 1), row["rowid"]),
            )
        # Passe 2 : positif
        self._conn.execute(
            "UPDATE expose_images SET position = -(position + 1) "
            "WHERE expose_id = ? AND position < 0",
            (expose_id,),
        )
        self._touch_updated(expose_id)
        self._conn.commit()

    def insert_image_at(self, expose_id: str, image_id: str, position: int):
        """Insère une image à la position donnée, décale les suivantes."""
        # Décaler les positions >= target vers le haut (en partant de la fin)
        self._conn.execute(
            "UPDATE expose_images SET position = -(position + 2) "
            "WHERE expose_id = ? AND position >= ?",
            (expose_id, position),
        )
        self._conn.execute(
            "UPDATE expose_images SET position = -(position + 1) "
            "WHERE expose_id = ? AND position < 0",
            (expose_id,),
        )
        # Insérer
        self._conn.execute(
            "INSERT INTO expose_images (expose_id, image_id, position) "
            "VALUES (?, ?, ?)",
            (expose_id, image_id, position),
        )
        self._touch_updated(expose_id)
        self._conn.commit()

    def duplicate_image(self, expose_id: str, image_id: str,
                        src_pos: int, target_pos: int):
        """Duplique une image (copie la note) et insère à target_pos."""
        # Récupérer la note source
        row = self._conn.execute(
            "SELECT note FROM expose_images "
            "WHERE expose_id = ? AND image_id = ? AND position = ?",
            (expose_id, image_id, src_pos),
        ).fetchone()
        note = row["note"] if row and row["note"] else ""

        # Décaler les positions >= target
        self._conn.execute(
            "UPDATE expose_images SET position = -(position + 2) "
            "WHERE expose_id = ? AND position >= ?",
            (expose_id, target_pos),
        )
        self._conn.execute(
            "UPDATE expose_images SET position = -(position + 1) "
            "WHERE expose_id = ? AND position < 0",
            (expose_id,),
        )
        # Insérer le doublon
        self._conn.execute(
            "INSERT INTO expose_images (expose_id, image_id, position, note) "
            "VALUES (?, ?, ?, ?)",
            (expose_id, image_id, target_pos, note),
        )
        self._touch_updated(expose_id)
        self._conn.commit()

    def get_image_file_ext(self, image_id: str) -> str | None:
        """Retourne l'extension de fichier d'une image, ou None si introuvable."""
        row = self._conn.execute(
            "SELECT file_ext FROM images WHERE id = ?", (image_id,)
        ).fetchone()
        return row["file_ext"] if row else None

    def _touch_updated(self, expose_id: str):
        self._conn.execute(
            "UPDATE exposes SET updated_at = datetime('now') WHERE id = ?",
            (expose_id,),
        )
