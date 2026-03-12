"""Singleton connexion SQLite — stockage dans ~/.obspilot/."""

import sqlite3
from pathlib import Path

from obspilot.db.schema import apply_migrations

_connection: sqlite3.Connection | None = None

DEFAULT_DATA_DIR = Path.home() / ".obspilot"
DEFAULT_DB_NAME = "obspilot.db"
LIBRARY_DIR_NAME = "library"


def get_data_dir() -> Path:
    """Retourne le répertoire de données (~/.obspilot/), le crée si besoin."""
    DEFAULT_DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DEFAULT_DATA_DIR


def get_library_dir() -> Path:
    """Retourne le répertoire bibliothèque (~/.obspilot/library/), le crée si besoin."""
    lib = get_data_dir() / LIBRARY_DIR_NAME
    lib.mkdir(parents=True, exist_ok=True)
    return lib


def init_db(db_path: Path | None = None) -> sqlite3.Connection:
    """Initialise la connexion et applique les migrations."""
    global _connection
    if _connection is not None:
        return _connection

    if db_path is None:
        db_path = get_data_dir() / DEFAULT_DB_NAME

    _connection = sqlite3.connect(str(db_path))
    _connection.execute("PRAGMA journal_mode=WAL")
    _connection.execute("PRAGMA foreign_keys=ON")
    _connection.row_factory = sqlite3.Row
    apply_migrations(_connection)
    return _connection


def get_db() -> sqlite3.Connection:
    """Retourne la connexion courante (init_db doit avoir été appelé)."""
    if _connection is None:
        raise RuntimeError("Base de données non initialisée — appelez init_db() d'abord.")
    return _connection


def close_db():
    """Ferme proprement la connexion."""
    global _connection
    if _connection is not None:
        _connection.close()
        _connection = None
