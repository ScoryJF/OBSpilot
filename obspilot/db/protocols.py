"""Protocols (interfaces) pour les repositories — abstraction DB."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from obspilot.db.repo_exposes import ExposeDetail, ExposeRecord
from obspilot.db.repo_favorites import FavoriteRecord
from obspilot.db.repo_images import ImageRecord
from obspilot.services.cues import CueSheet


@runtime_checkable
class ImageRepoProtocol(Protocol):
    """Interface publique du repository d'images."""

    def import_image(self, source_path: Path, width: int | None = None,
                     height: int | None = None) -> ImageRecord: ...

    def list_images(self) -> list[ImageRecord]: ...

    def get_image(self, image_id: str) -> ImageRecord | None: ...

    def delete_image(self, image_id: str) -> bool: ...

    def import_folder(self, folder: Path) -> list[ImageRecord]: ...


@runtime_checkable
class ExposeRepoProtocol(Protocol):
    """Interface publique du repository d'exposés."""

    # CRUD existant
    def create(self, name: str) -> ExposeRecord: ...

    def list_exposes(self) -> list[ExposeRecord]: ...

    def get_detail(self, expose_id: str) -> ExposeDetail | None: ...

    def add_image(self, expose_id: str, image_id: str, position: int,
                  note: str = "") -> None: ...

    def remove_image(self, expose_id: str, image_id: str, position: int) -> None: ...

    def update_note(self, expose_id: str, image_id: str, position: int,
                    note: str) -> None: ...

    def rename(self, expose_id: str, new_name: str) -> None: ...

    def delete(self, expose_id: str) -> bool: ...

    def create_from_images(self, name: str, image_ids: list[str]) -> ExposeRecord: ...

    # Nouvelles méthodes (Phase 2)
    def reorder_images(self, expose_id: str,
                       positions: list[tuple[str, int, int]]) -> None: ...

    def remove_images_and_compact(self, expose_id: str,
                                  items: list[tuple[str, int]]) -> None: ...

    def insert_image_at(self, expose_id: str, image_id: str,
                        position: int) -> None: ...

    def duplicate_image(self, expose_id: str, image_id: str,
                        src_pos: int, target_pos: int) -> None: ...

    def get_image_file_ext(self, image_id: str) -> str | None: ...


@runtime_checkable
class FavoriteRepoProtocol(Protocol):
    """Interface publique du repository de favoris."""

    def add(self, name: str, url: str, username: str = "",
            password: str = "") -> FavoriteRecord: ...

    def list_favorites(self) -> list[FavoriteRecord]: ...

    def get_password(self, fav_id: str) -> str: ...

    def update(self, fav_id: str, name: str | None = None,
               url: str | None = None, username: str | None = None,
               password: str | None = None) -> None: ...

    def delete(self, fav_id: str) -> bool: ...


@runtime_checkable
class CueRepoProtocol(Protocol):
    """Interface publique du repository de cues."""

    def load(self, expose_id: str) -> CueSheet: ...

    def save(self, expose_id: str, sheet: CueSheet) -> None: ...

    def delete(self, expose_id: str) -> None: ...
