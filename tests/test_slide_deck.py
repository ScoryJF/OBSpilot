"""Tests pour obspilot.models.slide_deck."""

import json
from pathlib import Path

import pytest

from obspilot.db.repo_exposes import ExposeRepository
from obspilot.db.repo_images import ImageRepository
from obspilot.models.slide_deck import SlideDeck, SlideItem


def test_slide_item_defaults():
    """SlideItem a un chemin, un index, et une note vide par défaut."""
    item = SlideItem(path=Path("/tmp/slide.png"), index=0)
    assert item.path == Path("/tmp/slide.png")
    assert item.index == 0
    assert item.note == ""


def test_slide_deck_empty():
    """Un SlideDeck vide a 0 slides."""
    deck = SlideDeck()
    assert len(deck) == 0


def test_slide_deck_load_folder(tmp_path):
    """SlideDeck charge les images d'un dossier."""
    # Créer des fichiers image factices
    (tmp_path / "01.png").write_bytes(b"fake png")
    (tmp_path / "02.jpg").write_bytes(b"fake jpg")
    (tmp_path / "notes.txt").write_text("not an image")
    (tmp_path / "03.bmp").write_bytes(b"fake bmp")

    deck = SlideDeck()
    deck.load_folder(tmp_path)

    assert len(deck) == 3
    assert deck[0].path.name == "01.png"
    assert deck[1].path.name == "02.jpg"
    assert deck[2].path.name == "03.bmp"


def test_slide_deck_notes(tmp_path):
    """Les notes sont sauvegardées et rechargées correctement."""
    (tmp_path / "slide.png").write_bytes(b"fake")

    deck = SlideDeck()
    deck.load_folder(tmp_path)
    deck.set_note(0, "Ma note de test")
    deck.save_notes()

    # Vérifier le fichier JSON
    notes_file = tmp_path / ".obspilot_notes.json"
    assert notes_file.exists()
    data = json.loads(notes_file.read_text(encoding="utf-8"))
    assert data["0"] == "Ma note de test"

    # Recharger
    deck2 = SlideDeck()
    deck2.load_folder(tmp_path)
    assert deck2.get_note(0) == "Ma note de test"


def test_slide_deck_notes_empty_not_saved(tmp_path):
    """Les notes vides ne sont pas écrites dans le fichier."""
    (tmp_path / "slide.png").write_bytes(b"fake")

    deck = SlideDeck()
    deck.load_folder(tmp_path)
    deck.set_note(0, "")
    deck.save_notes()

    notes_file = tmp_path / ".obspilot_notes.json"
    data = json.loads(notes_file.read_text(encoding="utf-8"))
    assert len(data) == 0


def test_slide_deck_image_extensions(tmp_path):
    """Seules les extensions d'images reconnues sont chargées."""
    for ext in [".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"]:
        (tmp_path / f"img{ext}").write_bytes(b"fake")
    (tmp_path / "doc.pdf").write_bytes(b"fake")
    (tmp_path / "data.csv").write_text("a,b")

    deck = SlideDeck()
    deck.load_folder(tmp_path)
    assert len(deck) == 6


# -- Helpers pour tests exposé -----------------------------------------

def _make_expose_deck(db_conn, tmp_path, count=3):
    """Crée un SlideDeck chargé depuis un exposé avec N images."""
    lib_dir = tmp_path / "library"
    lib_dir.mkdir(exist_ok=True)
    img_repo = ImageRepository(db_conn, library_dir=lib_dir)
    exp_repo = ExposeRepository(db_conn)

    records = []
    for i in range(count):
        p = tmp_path / f"slide_{i}.png"
        p.write_bytes(b"fake png")
        records.append(img_repo.import_image(p))

    expose = exp_repo.create_from_images("Test", [r.id for r in records])
    detail = exp_repo.get_detail(expose.id)

    deck = SlideDeck()
    deck.load_expose(detail, lib_dir, exp_repo, img_repo)
    return deck, records


# -- Tests mutations (mode exposé) ----------------------------------------

def test_require_expose_raises_in_folder_mode(tmp_path):
    """Les mutations lèvent RuntimeError en mode dossier."""
    (tmp_path / "img.png").write_bytes(b"fake")
    deck = SlideDeck()
    deck.load_folder(tmp_path)

    with pytest.raises(RuntimeError, match="mode exposé"):
        deck.delete_slides([0])


def test_delete_slides(db_conn, tmp_path):
    """delete_slides supprime et compacte."""
    deck, records = _make_expose_deck(db_conn, tmp_path, 4)
    assert len(deck) == 4

    deck.delete_slides([1, 3])
    assert len(deck) == 2
    assert deck[0].image_id == records[0].id
    assert deck[1].image_id == records[2].id


def test_duplicate_slides(db_conn, tmp_path):
    """duplicate_slides duplique les slides sélectionnées."""
    deck, records = _make_expose_deck(db_conn, tmp_path, 3)

    deck.duplicate_slides([1])
    assert len(deck) == 4
    assert deck[1].image_id == records[1].id
    assert deck[2].image_id == records[1].id  # doublon


def test_reorder_slides(db_conn, tmp_path):
    """reorder déplace des slides vers une nouvelle position."""
    deck, records = _make_expose_deck(db_conn, tmp_path, 4)

    # Déplacer slides 0 et 1 vers la position 3
    deck.reorder([0, 1], 3)
    assert len(deck) == 4
    # Après déplacement : [2, 0, 1, 3] -> indices basés sur les images
    assert deck[0].image_id == records[2].id
    assert deck[1].image_id == records[0].id
    assert deck[2].image_id == records[1].id
    assert deck[3].image_id == records[3].id


def test_insert_slide(db_conn, tmp_path):
    """insert_slide insère une image à la position donnée."""
    deck, records = _make_expose_deck(db_conn, tmp_path, 3)

    # Importer une nouvelle image
    lib_dir = tmp_path / "library"
    img_repo = ImageRepository(db_conn, library_dir=lib_dir)
    new_img_path = tmp_path / "new_slide.png"
    new_img_path.write_bytes(b"new fake png")
    new_record = img_repo.import_image(new_img_path)

    deck.insert_slide(new_record.id, 1)
    assert len(deck) == 4
    assert deck[1].image_id == new_record.id
