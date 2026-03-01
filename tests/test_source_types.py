"""Tests pour obspilot.source_types."""

from obspilot.source_types import SOURCE_TYPES


def test_source_types_not_empty():
    """Le dictionnaire SOURCE_TYPES n'est pas vide."""
    assert len(SOURCE_TYPES) > 0


def test_source_types_keys_are_strings():
    """Toutes les clés de SOURCE_TYPES sont des chaînes."""
    for key in SOURCE_TYPES:
        assert isinstance(key, str), f"Clé non-string: {key}"


def test_source_types_values_are_strings():
    """Toutes les valeurs de SOURCE_TYPES sont des chaînes."""
    for key, value in SOURCE_TYPES.items():
        assert isinstance(value, str), f"Valeur non-string pour '{key}': {value}"


def test_expected_sources_present():
    """Les types de sources essentiels sont présents."""
    expected = ["Capture d'écran", "Navigateur", "Image", "Webcam"]
    for name in expected:
        assert name in SOURCE_TYPES, f"Type manquant: {name}"
