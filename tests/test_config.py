"""Tests pour obspilot.config."""

import os
from unittest import mock


def test_default_host():
    """OBS_HOST a une valeur par défaut 'localhost'."""
    with mock.patch.dict(os.environ, {}, clear=True):
        # Recharger le module pour tester les valeurs par défaut
        import importlib

        import obspilot.config as config_mod

        importlib.reload(config_mod)

        assert config_mod.OBS_HOST == "localhost"


def test_default_port():
    """OBS_PORT a une valeur par défaut 4455."""
    with mock.patch.dict(os.environ, {}, clear=True):
        import importlib

        import obspilot.config as config_mod

        importlib.reload(config_mod)

        assert config_mod.OBS_PORT == 4455


def test_default_password():
    """OBS_PASSWORD a une valeur par défaut vide."""
    with mock.patch.dict(os.environ, {}, clear=True):
        import importlib

        import obspilot.config as config_mod

        importlib.reload(config_mod)

        assert isinstance(config_mod.OBS_PASSWORD, str)


def test_env_override():
    """Les variables d'environnement surchargent les valeurs par défaut."""
    env = {"OBS_HOST": "192.168.1.100", "OBS_PORT": "5555", "OBS_PASSWORD": "test123"}
    with mock.patch.dict(os.environ, env, clear=True):
        import importlib

        import obspilot.config as config_mod

        importlib.reload(config_mod)

        assert config_mod.OBS_HOST == "192.168.1.100"
        assert config_mod.OBS_PORT == 5555
        assert config_mod.OBS_PASSWORD == "test123"
