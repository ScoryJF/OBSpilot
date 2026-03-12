"""Tests pour FavoriteRepository."""

from obspilot.db.repo_favorites import FavoriteRepository


def test_add_favorite(db_conn):
    repo = FavoriteRepository(db_conn)
    fav = repo.add("YouTube", "https://youtube.com", "user@gmail.com", "secret123")

    assert fav.name == "YouTube"
    assert fav.url == "https://youtube.com"
    assert fav.username == "user@gmail.com"


def test_list_favorites(db_conn):
    repo = FavoriteRepository(db_conn)
    repo.add("Google", "https://google.com")
    repo.add("YouTube", "https://youtube.com")

    favs = repo.list_favorites()
    assert len(favs) == 2
    # Trié par nom
    assert favs[0].name == "Google"
    assert favs[1].name == "YouTube"


def test_get_password(db_conn):
    repo = FavoriteRepository(db_conn)
    fav = repo.add("Test", "https://example.com", password="mon_secret")

    pwd = repo.get_password(fav.id)
    assert pwd == "mon_secret"


def test_get_password_empty(db_conn):
    repo = FavoriteRepository(db_conn)
    fav = repo.add("No Password", "https://example.com")

    pwd = repo.get_password(fav.id)
    assert pwd == ""


def test_update_favorite(db_conn):
    repo = FavoriteRepository(db_conn)
    fav = repo.add("Old", "https://old.com")

    repo.update(fav.id, name="New", url="https://new.com")
    favs = repo.list_favorites()
    assert favs[0].name == "New"
    assert favs[0].url == "https://new.com"


def test_update_password(db_conn):
    repo = FavoriteRepository(db_conn)
    fav = repo.add("Test", "https://example.com", password="old_pwd")

    repo.update(fav.id, password="new_pwd")
    assert repo.get_password(fav.id) == "new_pwd"


def test_delete_favorite(db_conn):
    repo = FavoriteRepository(db_conn)
    fav = repo.add("Delete Me", "https://example.com")

    assert repo.delete(fav.id) is True
    assert repo.list_favorites() == []


def test_delete_nonexistent(db_conn):
    repo = FavoriteRepository(db_conn)
    assert repo.delete("nonexistent-id") is False


def test_password_not_in_record(db_conn):
    """Le mot de passe n'est jamais exposé dans FavoriteRecord."""
    repo = FavoriteRepository(db_conn)
    fav = repo.add("Test", "https://example.com", password="secret")

    # FavoriteRecord n'a pas de champ password
    assert not hasattr(fav, "password")
    assert not hasattr(fav, "encrypted_pwd")
