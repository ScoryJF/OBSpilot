"""Tests pour les migrations et le schéma DB."""

import sqlite3

from obspilot.db.schema import apply_migrations, get_current_version


def test_apply_migrations_creates_tables(db_conn):
    """Les migrations créent toutes les tables attendues."""
    tables = {
        row[0]
        for row in db_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    assert "schema_version" in tables
    assert "images" in tables
    assert "exposes" in tables
    assert "expose_images" in tables
    assert "favorite_urls" in tables
    assert "expose_cues" in tables


def test_schema_version_is_2(db_conn):
    assert get_current_version(db_conn) == 2


def test_migrations_idempotent(db_conn):
    """Appliquer les migrations deux fois ne casse rien."""
    apply_migrations(db_conn)
    assert get_current_version(db_conn) == 2


def test_foreign_keys_enabled(db_conn):
    """PRAGMA foreign_keys est activé."""
    row = db_conn.execute("PRAGMA foreign_keys").fetchone()
    assert row[0] == 1


def test_empty_db_version_is_zero(tmp_path):
    """Une DB vide retourne version 0."""
    conn = sqlite3.connect(str(tmp_path / "empty.db"))
    assert get_current_version(conn) == 0
    conn.close()
