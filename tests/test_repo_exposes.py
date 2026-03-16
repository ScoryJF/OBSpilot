"""Tests pour ExposeRepository."""

from obspilot.db.repo_exposes import ExposeRepository
from obspilot.db.repo_images import ImageRepository


def _import_images(db_conn, tmp_path, count=3):
    """Helper : importe N images et retourne leurs IDs."""
    lib_dir = tmp_path / "library"
    lib_dir.mkdir(exist_ok=True)
    repo = ImageRepository(db_conn, library_dir=lib_dir)
    ids = []
    for i in range(count):
        path = tmp_path / f"img_{i}.png"
        path.write_bytes(b"fake")
        record = repo.import_image(path)
        ids.append(record.id)
    return ids


def test_create_expose(db_conn):
    repo = ExposeRepository(db_conn)
    record = repo.create("Ma présentation")
    assert record.name == "Ma présentation"
    assert record.id


def test_list_exposes(db_conn):
    repo = ExposeRepository(db_conn)
    repo.create("Exposé A")
    repo.create("Exposé B")
    exposes = repo.list_exposes()
    assert len(exposes) == 2


def test_add_images_and_get_detail(db_conn, tmp_path):
    image_ids = _import_images(db_conn, tmp_path, 3)
    repo = ExposeRepository(db_conn)
    expose = repo.create("Test")

    for pos, img_id in enumerate(image_ids):
        repo.add_image(expose.id, img_id, pos)

    detail = repo.get_detail(expose.id)
    assert detail is not None
    assert len(detail.images) == 3
    assert detail.images[0].position == 0
    assert detail.images[2].position == 2


def test_remove_image(db_conn, tmp_path):
    image_ids = _import_images(db_conn, tmp_path, 2)
    repo = ExposeRepository(db_conn)
    expose = repo.create("Test")
    repo.add_image(expose.id, image_ids[0], 0)
    repo.add_image(expose.id, image_ids[1], 1)

    repo.remove_image(expose.id, image_ids[0], 0)
    detail = repo.get_detail(expose.id)
    assert len(detail.images) == 1


def test_update_note(db_conn, tmp_path):
    image_ids = _import_images(db_conn, tmp_path, 1)
    repo = ExposeRepository(db_conn)
    expose = repo.create("Test")
    repo.add_image(expose.id, image_ids[0], 0)

    repo.update_note(expose.id, image_ids[0], 0, "Ma note")
    detail = repo.get_detail(expose.id)
    assert detail.images[0].note == "Ma note"


def test_rename_expose(db_conn):
    repo = ExposeRepository(db_conn)
    expose = repo.create("Ancien nom")
    repo.rename(expose.id, "Nouveau nom")

    exposes = repo.list_exposes()
    assert exposes[0].name == "Nouveau nom"


def test_delete_expose_cascades(db_conn, tmp_path):
    image_ids = _import_images(db_conn, tmp_path, 1)
    repo = ExposeRepository(db_conn)
    expose = repo.create("À supprimer")
    repo.add_image(expose.id, image_ids[0], 0)

    assert repo.delete(expose.id) is True
    assert repo.get_detail(expose.id) is None

    # L'image existe toujours dans la bibliothèque
    row = db_conn.execute("SELECT id FROM images WHERE id = ?", (image_ids[0],)).fetchone()
    assert row is not None


def test_create_from_images(db_conn, tmp_path):
    image_ids = _import_images(db_conn, tmp_path, 3)
    repo = ExposeRepository(db_conn)
    expose = repo.create_from_images("Depuis dossier", image_ids)

    detail = repo.get_detail(expose.id)
    assert len(detail.images) == 3
    assert [img.image_id for img in detail.images] == image_ids


def test_same_image_reused(db_conn, tmp_path):
    """Une même image peut être à plusieurs positions."""
    image_ids = _import_images(db_conn, tmp_path, 1)
    repo = ExposeRepository(db_conn)
    expose = repo.create("Réutilisation")

    repo.add_image(expose.id, image_ids[0], 0)
    repo.add_image(expose.id, image_ids[0], 1)

    detail = repo.get_detail(expose.id)
    assert len(detail.images) == 2


# -- Nouvelles méthodes (Phase 2) -----------------------------------------


def test_reorder_images(db_conn, tmp_path):
    """reorder_images inverse l'ordre de 3 images."""
    image_ids = _import_images(db_conn, tmp_path, 3)
    repo = ExposeRepository(db_conn)
    expose = repo.create_from_images("Test reorder", image_ids)

    # Inverser : 0→2, 1→1, 2→0
    positions = [
        (image_ids[0], 0, 2),
        (image_ids[2], 2, 0),
    ]
    repo.reorder_images(expose.id, positions)

    detail = repo.get_detail(expose.id)
    ids_ordered = [img.image_id for img in detail.images]
    assert ids_ordered == [image_ids[2], image_ids[1], image_ids[0]]


def test_reorder_images_no_pk_violation(db_conn, tmp_path):
    """reorder_images gère le swap sans violation de PK."""
    image_ids = _import_images(db_conn, tmp_path, 2)
    repo = ExposeRepository(db_conn)
    expose = repo.create_from_images("Swap test", image_ids)

    # Swap positions 0 et 1
    positions = [
        (image_ids[0], 0, 1),
        (image_ids[1], 1, 0),
    ]
    repo.reorder_images(expose.id, positions)

    detail = repo.get_detail(expose.id)
    assert detail.images[0].image_id == image_ids[1]
    assert detail.images[1].image_id == image_ids[0]


def test_remove_images_and_compact(db_conn, tmp_path):
    """Supprime le milieu et vérifie la renumérotation contiguë."""
    image_ids = _import_images(db_conn, tmp_path, 4)
    repo = ExposeRepository(db_conn)
    expose = repo.create_from_images("Compact", image_ids)

    # Supprimer les positions 1 et 3
    items = [(image_ids[1], 1), (image_ids[3], 3)]
    repo.remove_images_and_compact(expose.id, items)

    detail = repo.get_detail(expose.id)
    assert len(detail.images) == 2
    assert detail.images[0].position == 0
    assert detail.images[1].position == 1
    assert detail.images[0].image_id == image_ids[0]
    assert detail.images[1].image_id == image_ids[2]


def test_remove_all_images(db_conn, tmp_path):
    """Supprimer toutes les images laisse un exposé vide."""
    image_ids = _import_images(db_conn, tmp_path, 2)
    repo = ExposeRepository(db_conn)
    expose = repo.create_from_images("Vider", image_ids)

    items = [(image_ids[0], 0), (image_ids[1], 1)]
    repo.remove_images_and_compact(expose.id, items)

    detail = repo.get_detail(expose.id)
    assert len(detail.images) == 0


def test_insert_image_at(db_conn, tmp_path):
    """Insère une image au milieu et vérifie le décalage."""
    image_ids = _import_images(db_conn, tmp_path, 4)
    repo = ExposeRepository(db_conn)
    expose = repo.create_from_images("Insert", image_ids[:3])

    # Insérer la 4e image à la position 1
    repo.insert_image_at(expose.id, image_ids[3], 1)

    detail = repo.get_detail(expose.id)
    assert len(detail.images) == 4
    ids_ordered = [img.image_id for img in detail.images]
    assert ids_ordered == [image_ids[0], image_ids[3], image_ids[1], image_ids[2]]
    assert [img.position for img in detail.images] == [0, 1, 2, 3]


def test_duplicate_image(db_conn, tmp_path):
    """Duplique une image avec sa note."""
    image_ids = _import_images(db_conn, tmp_path, 2)
    repo = ExposeRepository(db_conn)
    expose = repo.create_from_images("Dup", image_ids)
    repo.update_note(expose.id, image_ids[0], 0, "Note originale")

    repo.duplicate_image(expose.id, image_ids[0], 0, 1)

    detail = repo.get_detail(expose.id)
    assert len(detail.images) == 3
    assert detail.images[0].image_id == image_ids[0]
    assert detail.images[1].image_id == image_ids[0]  # doublon
    assert detail.images[1].note == "Note originale"
    assert detail.images[2].image_id == image_ids[1]


def test_duplicate_image_at_end(db_conn, tmp_path):
    """Duplique une image à la fin."""
    image_ids = _import_images(db_conn, tmp_path, 2)
    repo = ExposeRepository(db_conn)
    expose = repo.create_from_images("Dup end", image_ids)

    repo.duplicate_image(expose.id, image_ids[1], 1, 2)

    detail = repo.get_detail(expose.id)
    assert len(detail.images) == 3
    assert detail.images[2].image_id == image_ids[1]


def test_get_image_file_ext(db_conn, tmp_path):
    """get_image_file_ext retourne l'extension correcte."""
    image_ids = _import_images(db_conn, tmp_path, 1)
    repo = ExposeRepository(db_conn)

    ext = repo.get_image_file_ext(image_ids[0])
    assert ext == ".png"


def test_get_image_file_ext_not_found(db_conn):
    """get_image_file_ext retourne None pour un ID inexistant."""
    repo = ExposeRepository(db_conn)
    assert repo.get_image_file_ext("non-existent-id") is None
