"""Migrations SQLite pour OBSpilot."""

import sqlite3

MIGRATIONS: dict[int, str] = {
    1: """
        CREATE TABLE IF NOT EXISTS schema_version (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS images (
            id TEXT PRIMARY KEY,
            original_name TEXT NOT NULL,
            file_ext TEXT NOT NULL,
            imported_at TEXT NOT NULL DEFAULT (datetime('now')),
            width INTEGER,
            height INTEGER
        );

        CREATE TABLE IF NOT EXISTS exposes (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS expose_images (
            expose_id TEXT NOT NULL,
            image_id TEXT NOT NULL,
            position INTEGER NOT NULL,
            note TEXT DEFAULT '',
            PRIMARY KEY (expose_id, image_id, position),
            FOREIGN KEY (expose_id) REFERENCES exposes(id) ON DELETE CASCADE,
            FOREIGN KEY (image_id) REFERENCES images(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS favorite_urls (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            url TEXT NOT NULL,
            username TEXT DEFAULT '',
            encrypted_pwd BLOB,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
    """,
    2: """
        CREATE TABLE IF NOT EXISTS expose_cues (
            expose_id TEXT NOT NULL,
            slide_position INTEGER NOT NULL,
            cue_type TEXT NOT NULL,
            label TEXT DEFAULT '',
            FOREIGN KEY (expose_id) REFERENCES exposes(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_expose_cues_expose
            ON expose_cues(expose_id, slide_position);
    """,
}


def get_current_version(conn: sqlite3.Connection) -> int:
    """Retourne la version courante du schéma (0 si aucune table)."""
    try:
        row = conn.execute(
            "SELECT MAX(version) FROM schema_version"
        ).fetchone()
        return row[0] or 0
    except sqlite3.OperationalError:
        return 0


def apply_migrations(conn: sqlite3.Connection):
    """Applique les migrations non encore exécutées."""
    current = get_current_version(conn)
    for version in sorted(MIGRATIONS.keys()):
        if version > current:
            conn.executescript(MIGRATIONS[version])
            conn.execute(
                "INSERT INTO schema_version (version) VALUES (?)",
                (version,),
            )
            conn.commit()
