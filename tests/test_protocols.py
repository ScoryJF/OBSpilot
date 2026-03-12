"""Tests de conformité des repositories aux Protocols."""

from obspilot.db.protocols import (
    ExposeRepoProtocol,
    FavoriteRepoProtocol,
    ImageRepoProtocol,
)
from obspilot.db.repo_exposes import ExposeRepository
from obspilot.db.repo_favorites import FavoriteRepository
from obspilot.db.repo_images import ImageRepository


def test_image_repo_implements_protocol():
    assert isinstance(ImageRepository.__new__(ImageRepository), ImageRepoProtocol)


def test_expose_repo_implements_protocol():
    assert isinstance(ExposeRepository.__new__(ExposeRepository), ExposeRepoProtocol)


def test_favorite_repo_implements_protocol():
    assert isinstance(FavoriteRepository.__new__(FavoriteRepository), FavoriteRepoProtocol)
