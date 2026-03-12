"""Couche base de données SQLite pour OBSpilot."""

from obspilot.db.connection import close_db, get_db, init_db
from obspilot.db.protocols import (
    CueRepoProtocol,
    ExposeRepoProtocol,
    FavoriteRepoProtocol,
    ImageRepoProtocol,
)
from obspilot.db.repo_cues import CueRepository
from obspilot.db.repo_exposes import ExposeRepository
from obspilot.db.repo_favorites import FavoriteRepository
from obspilot.db.repo_images import ImageRepository

__all__ = [
    "init_db",
    "get_db",
    "close_db",
    "ImageRepository",
    "ExposeRepository",
    "FavoriteRepository",
    "CueRepository",
    "ImageRepoProtocol",
    "ExposeRepoProtocol",
    "FavoriteRepoProtocol",
    "CueRepoProtocol",
]
