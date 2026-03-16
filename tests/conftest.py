"""Fixtures partagées pour les tests OBSpilot."""

import sqlite3

import pytest

from obspilot.db.schema import apply_migrations


@pytest.fixture
def db_conn(tmp_path):
    """Connexion SQLite en mémoire avec migrations appliquées."""
    db_path = tmp_path / "test.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys=ON")
    conn.row_factory = sqlite3.Row
    apply_migrations(conn)
    yield conn
    conn.close()
