"""Modèle de deck de slides (images)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from obspilot.db.protocols import ExposeRepoProtocol, ImageRepoProtocol
    from obspilot.db.repo_exposes import ExposeDetail


@dataclass
class SlideItem:
    """Une slide individuelle."""

    path: Path
    index: int
    note: str = ""
    image_id: str | None = None


@dataclass
class SlideDeck:
    """Collection de slides chargées depuis un dossier d'images ou un exposé DB."""

    folder: Path | None = None
    slides: list[SlideItem] = field(default_factory=list)
    _notes: dict[int, str] = field(default_factory=dict)
    _expose_id: str | None = field(default=None, repr=False)
    _expose_repo: ExposeRepoProtocol | None = field(default=None, repr=False)
    _image_repo: ImageRepoProtocol | None = field(default=None, repr=False)
    _library_dir: Path | None = field(default=None, repr=False)

    IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}

    @property
    def is_expose(self) -> bool:
        """True si ce deck est chargé depuis un exposé DB."""
        return self._expose_id is not None

    def load_folder(self, folder: Path):
        """Charge toutes les images d'un dossier, triées par nom."""
        self.folder = folder
        self._expose_id = None
        self._expose_repo = None
        self._image_repo = None
        self._library_dir = None
        files = sorted(
            f for f in folder.iterdir()
            if f.is_file() and f.suffix.lower() in self.IMAGE_EXTENSIONS
        )
        self.slides = [SlideItem(path=f, index=i) for i, f in enumerate(files)]
        self._load_notes()
        for slide in self.slides:
            slide.note = self._notes.get(slide.index, "")

    def load_expose(self, detail: ExposeDetail, library_dir: Path,
                    expose_repo: ExposeRepoProtocol,
                    image_repo: ImageRepoProtocol | None = None):
        """Charge un exposé depuis la DB."""
        self.folder = None
        self._expose_id = detail.id
        self._expose_repo = expose_repo
        self._image_repo = image_repo
        self._library_dir = library_dir
        self._notes = {}
        self.slides = []

        for img in detail.images:
            file_ext = expose_repo.get_image_file_ext(img.image_id)
            if file_ext is None:
                continue
            file_path = library_dir / f"{img.image_id}{file_ext}"
            slide = SlideItem(
                path=file_path,
                index=img.position,
                note=img.note,
                image_id=img.image_id,
            )
            self.slides.append(slide)
            self._notes[img.position] = img.note

    # -- Mutations (mode exposé uniquement) --------------------------------

    def reorder(self, old_indices: list[int], target_index: int):
        """Déplace les slides sélectionnées vers la position cible."""
        self._require_expose()
        # Construire la liste de positions à déplacer
        selected = [self.slides[i] for i in sorted(old_indices)]
        remaining = [s for i, s in enumerate(self.slides) if i not in set(old_indices)]

        # Ajuster l'index cible : combien de sélectionnés étaient avant target
        count_before = sum(1 for i in old_indices if i < target_index)
        insert_at = target_index - count_before

        # Nouvelle liste ordonnée
        new_order = remaining[:insert_at] + selected + remaining[insert_at:]

        # Construire les tuples (image_id, old_position, new_position)
        positions = []
        for new_pos, slide in enumerate(new_order):
            if slide.index != new_pos:
                positions.append((slide.image_id, slide.index, new_pos))

        if positions:
            self._expose_repo.reorder_images(self._expose_id, positions)

        self._reload_from_db()

    def delete_slides(self, indices: list[int]):
        """Supprime les slides aux indices donnés et compacte."""
        self._require_expose()
        items = [(self.slides[i].image_id, self.slides[i].index)
                 for i in sorted(indices)]
        self._expose_repo.remove_images_and_compact(self._expose_id, items)
        self._reload_from_db()

    def duplicate_slides(self, indices: list[int]):
        """Duplique chaque slide après son original."""
        self._require_expose()
        # Dupliquer en partant de la fin pour ne pas décaler les indices
        for idx in sorted(indices, reverse=True):
            slide = self.slides[idx]
            self._expose_repo.duplicate_image(
                self._expose_id, slide.image_id, slide.index, slide.index + 1
            )
        self._reload_from_db()

    def insert_slide(self, image_id: str, position: int):
        """Insère une nouvelle slide à la position donnée."""
        self._require_expose()
        self._expose_repo.insert_image_at(self._expose_id, image_id, position)
        self._reload_from_db()

    def _reload_from_db(self):
        """Recharge l'exposé complet depuis la DB."""
        if self._expose_repo is None or self._expose_id is None:
            return
        detail = self._expose_repo.get_detail(self._expose_id)
        if detail is None:
            return
        self.load_expose(detail, self._library_dir, self._expose_repo,
                         self._image_repo)

    def _require_expose(self):
        """Guard : lève RuntimeError si pas en mode exposé."""
        if not self.is_expose:
            raise RuntimeError("Les mutations ne sont possibles qu'en mode exposé.")

    # -- Accès notes -------------------------------------------------------

    def __len__(self):
        return len(self.slides)

    def __getitem__(self, index: int) -> SlideItem:
        return self.slides[index]

    @property
    def notes_path(self) -> Path | None:
        if self.folder is None:
            return None
        return self.folder / ".obspilot_notes.json"

    def get_note(self, index: int) -> str:
        return self._notes.get(index, "")

    def set_note(self, index: int, text: str):
        self._notes[index] = text
        if index < len(self.slides):
            self.slides[index].note = text

    def save_notes(self):
        """Sauvegarde les notes — DB si exposé, JSON sidecar sinon."""
        if self.is_expose:
            self._save_notes_db()
        else:
            self._save_notes_json()

    def _save_notes_json(self):
        """Sauvegarde les notes en JSON sidecar."""
        if self.notes_path is None:
            return
        data = {str(k): v for k, v in self._notes.items() if v.strip()}
        self.notes_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def _save_notes_db(self):
        """Sauvegarde les notes dans la DB pour un exposé."""
        if self._expose_repo is None or self._expose_id is None:
            return
        for slide in self.slides:
            if slide.image_id:
                self._expose_repo.update_note(
                    self._expose_id, slide.image_id, slide.index, slide.note
                )

    def _load_notes(self):
        """Charge les notes depuis le fichier JSON sidecar."""
        self._notes = {}
        if self.notes_path and self.notes_path.exists():
            try:
                data = json.loads(self.notes_path.read_text(encoding="utf-8"))
                self._notes = {int(k): v for k, v in data.items()}
            except (json.JSONDecodeError, ValueError):
                pass
