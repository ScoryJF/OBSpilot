"""Tests pour ImageRepository."""

from pathlib import Path

from obspilot.db.repo_images import ImageRepository


def _create_test_image(folder: Path, name: str) -> Path:
    """Crée un faux fichier image pour les tests."""
    path = folder / name
    path.write_bytes(b"fake image data")
    return path


def test_import_image(db_conn, tmp_path):
    lib_dir = tmp_path / "library"
    lib_dir.mkdir()
    repo = ImageRepository(db_conn, library_dir=lib_dir)

    src = _create_test_image(tmp_path, "photo.png")
    record = repo.import_image(src)

    assert record.original_name == "photo.png"
    assert record.file_ext == ".png"
    assert (lib_dir / f"{record.id}.png").exists()


def test_list_images(db_conn, tmp_path):
    lib_dir = tmp_path / "library"
    lib_dir.mkdir()
    repo = ImageRepository(db_conn, library_dir=lib_dir)

    _create_test_image(tmp_path, "a.jpg")
    _create_test_image(tmp_path, "b.png")
    repo.import_image(tmp_path / "a.jpg")
    repo.import_image(tmp_path / "b.png")

    images = repo.list_images()
    assert len(images) == 2


def test_delete_image(db_conn, tmp_path):
    lib_dir = tmp_path / "library"
    lib_dir.mkdir()
    repo = ImageRepository(db_conn, library_dir=lib_dir)

    src = _create_test_image(tmp_path, "delete_me.png")
    record = repo.import_image(src)

    assert repo.delete_image(record.id) is True
    assert repo.get_image(record.id) is None
    assert not (lib_dir / f"{record.id}.png").exists()


def test_delete_nonexistent(db_conn, tmp_path):
    lib_dir = tmp_path / "library"
    lib_dir.mkdir()
    repo = ImageRepository(db_conn, library_dir=lib_dir)
    assert repo.delete_image("nonexistent-id") is False


def test_import_folder(db_conn, tmp_path):
    lib_dir = tmp_path / "library"
    lib_dir.mkdir()
    repo = ImageRepository(db_conn, library_dir=lib_dir)

    img_folder = tmp_path / "slides"
    img_folder.mkdir()
    _create_test_image(img_folder, "01.png")
    _create_test_image(img_folder, "02.jpg")
    _create_test_image(img_folder, "notes.txt")  # pas une image

    records = repo.import_folder(img_folder)
    assert len(records) == 2
    assert all(r.file_ext in (".png", ".jpg") for r in records)


def test_import_with_dimensions(db_conn, tmp_path):
    lib_dir = tmp_path / "library"
    lib_dir.mkdir()
    repo = ImageRepository(db_conn, library_dir=lib_dir)

    src = _create_test_image(tmp_path, "sized.png")
    record = repo.import_image(src, width=1920, height=1080)

    assert record.width == 1920
    assert record.height == 1080
