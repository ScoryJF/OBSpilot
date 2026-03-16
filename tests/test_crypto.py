"""Tests pour le module de chiffrement."""

from obspilot.db.crypto import decrypt_password, encrypt_password, get_fernet


def test_round_trip():
    """Chiffrer puis déchiffrer retourne le texte original."""
    original = "mon_mot_de_passe_secret"
    encrypted = encrypt_password(original)
    decrypted = decrypt_password(encrypted)
    assert decrypted == original


def test_empty_password():
    """Un mot de passe vide retourne des bytes vides."""
    assert encrypt_password("") == b""
    assert decrypt_password(b"") == ""


def test_encrypted_is_different():
    """Le texte chiffré est différent du texte clair."""
    original = "secret"
    encrypted = encrypt_password(original)
    assert encrypted != original.encode()


def test_fernet_consistent():
    """get_fernet retourne des instances avec la même clé."""
    f1 = get_fernet()
    f2 = get_fernet()
    # Chiffrer avec l'un, déchiffrer avec l'autre
    token = f1.encrypt(b"test")
    assert f2.decrypt(token) == b"test"


def test_unicode_password():
    """Les mots de passe avec caractères spéciaux fonctionnent."""
    original = "pässwörd_été_日本語"
    encrypted = encrypt_password(original)
    assert decrypt_password(encrypted) == original
