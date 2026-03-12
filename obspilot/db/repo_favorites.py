"""Repository pour les URLs favorites avec credentials chiffrés."""

import sqlite3
import uuid
from dataclasses import dataclass

from obspilot.db.crypto import decrypt_password, encrypt_password


@dataclass
class FavoriteRecord:
    """Enregistrement d'un favori (sans mot de passe déchiffré)."""

    id: str
    name: str
    url: str
    username: str
    created_at: str


class FavoriteRepository:
    """Gestion des URLs favorites."""

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    def add(self, name: str, url: str, username: str = "", password: str = "") -> FavoriteRecord:
        """Ajoute un nouveau favori."""
        fav_id = str(uuid.uuid4())
        encrypted = encrypt_password(password) if password else None

        self._conn.execute(
            "INSERT INTO favorite_urls (id, name, url, username, encrypted_pwd) "
            "VALUES (?, ?, ?, ?, ?)",
            (fav_id, name, url, username, encrypted),
        )
        self._conn.commit()
        return self._get_record(fav_id)

    def list_favorites(self) -> list[FavoriteRecord]:
        """Liste tous les favoris."""
        rows = self._conn.execute(
            "SELECT id, name, url, username, created_at FROM favorite_urls ORDER BY name"
        ).fetchall()
        return [
            FavoriteRecord(
                id=r["id"], name=r["name"], url=r["url"],
                username=r["username"] or "", created_at=r["created_at"],
            )
            for r in rows
        ]

    def get_password(self, fav_id: str) -> str:
        """Déchiffre et retourne le mot de passe d'un favori."""
        row = self._conn.execute(
            "SELECT encrypted_pwd FROM favorite_urls WHERE id = ?", (fav_id,)
        ).fetchone()
        if row is None or row["encrypted_pwd"] is None:
            return ""
        return decrypt_password(row["encrypted_pwd"])

    def update(self, fav_id: str, name: str | None = None, url: str | None = None,
               username: str | None = None, password: str | None = None):
        """Met à jour un favori (seuls les champs non-None sont modifiés)."""
        updates = []
        params = []
        if name is not None:
            updates.append("name = ?")
            params.append(name)
        if url is not None:
            updates.append("url = ?")
            params.append(url)
        if username is not None:
            updates.append("username = ?")
            params.append(username)
        if password is not None:
            updates.append("encrypted_pwd = ?")
            params.append(encrypt_password(password))

        if not updates:
            return

        params.append(fav_id)
        self._conn.execute(
            f"UPDATE favorite_urls SET {', '.join(updates)} WHERE id = ?",
            params,
        )
        self._conn.commit()

    def delete(self, fav_id: str) -> bool:
        """Supprime un favori."""
        cursor = self._conn.execute(
            "DELETE FROM favorite_urls WHERE id = ?", (fav_id,)
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def _get_record(self, fav_id: str) -> FavoriteRecord:
        row = self._conn.execute(
            "SELECT id, name, url, username, created_at FROM favorite_urls WHERE id = ?",
            (fav_id,),
        ).fetchone()
        return FavoriteRecord(
            id=row["id"], name=row["name"], url=row["url"],
            username=row["username"] or "", created_at=row["created_at"],
        )
