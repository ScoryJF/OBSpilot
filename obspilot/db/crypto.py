"""Chiffrement Fernet pour les mots de passe favoris.

Clé dérivée de l'identité machine (protection casuelle, pas haute sécurité).
"""

import base64
import hashlib
import platform
import uuid

from cryptography.fernet import Fernet


def _derive_key() -> bytes:
    """Dérive une clé Fernet à partir de l'identité machine."""
    machine_id = f"{platform.node()}-{uuid.getnode()}"
    digest = hashlib.sha256(machine_id.encode()).digest()
    return base64.urlsafe_b64encode(digest)


def get_fernet() -> Fernet:
    """Retourne une instance Fernet avec la clé machine."""
    return Fernet(_derive_key())


def encrypt_password(password: str) -> bytes:
    """Chiffre un mot de passe en bytes."""
    if not password:
        return b""
    return get_fernet().encrypt(password.encode())


def decrypt_password(encrypted: bytes) -> str:
    """Déchiffre un mot de passe."""
    if not encrypted:
        return ""
    return get_fernet().decrypt(encrypted).decode()
