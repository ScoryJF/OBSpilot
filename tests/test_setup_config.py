"""Tests pour obspilot.services.setup_config."""

import json

import pytest

from obspilot.services.setup_config import SetupConfig, load_config, save_config


class TestSetupConfigDefaults:
    """Valeurs par défaut sans fichier ni .env."""

    def test_default_scene_name(self):
        config = SetupConfig()
        assert config.scene_name == "OBSpilot"

    def test_default_sources_empty(self):
        config = SetupConfig()
        assert config.main_source == ""
        assert config.camera_source == ""
        assert config.top_right_source == ""


class TestLoadConfig:
    """Chargement depuis un fichier JSON."""

    def test_load_from_json(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text(json.dumps({
            "scene_name": "TestScene",
            "main_source": "Source1",
            "camera_source": "Cam1",
            "top_right_source": "Logo",
        }), encoding="utf-8")

        config = load_config(config_file)
        assert config.scene_name == "TestScene"
        assert config.main_source == "Source1"
        assert config.camera_source == "Cam1"
        assert config.top_right_source == "Logo"

    def test_load_missing_file_returns_defaults(self, tmp_path):
        config_file = tmp_path / "nonexistent.json"
        config = load_config(config_file)
        # Devrait retourner un config valide (migration ou défauts)
        assert isinstance(config, SetupConfig)
        assert config.scene_name  # Au minimum un nom de scène

    def test_load_invalid_json_returns_defaults(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text("not valid json {{{{", encoding="utf-8")
        config = load_config(config_file)
        assert isinstance(config, SetupConfig)
        assert config.scene_name  # Fallback valide

    def test_load_json_not_object_returns_defaults(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text(json.dumps([1, 2, 3]), encoding="utf-8")
        config = load_config(config_file)
        assert isinstance(config, SetupConfig)
        assert config.scene_name

    def test_load_partial_json_fills_defaults(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text(json.dumps({
            "scene_name": "Custom",
        }), encoding="utf-8")

        config = load_config(config_file)
        assert config.scene_name == "Custom"
        assert config.main_source == ""
        assert config.camera_source == ""


class TestSaveConfig:
    """Sauvegarde dans un fichier JSON."""

    def test_save_creates_file(self, tmp_path):
        config_file = tmp_path / "subdir" / "config.json"
        config = SetupConfig(scene_name="Test", main_source="S1")

        result = save_config(config, config_file)
        assert result is True
        assert config_file.exists()

    def test_save_and_load_roundtrip(self, tmp_path):
        config_file = tmp_path / "config.json"
        original = SetupConfig(
            scene_name="MyScene",
            main_source="Présentation",
            camera_source="Webcam HD",
            top_right_source="Timer",
        )

        save_config(original, config_file)
        loaded = load_config(config_file)

        assert loaded.scene_name == original.scene_name
        assert loaded.main_source == original.main_source
        assert loaded.camera_source == original.camera_source
        assert loaded.top_right_source == original.top_right_source

    def test_save_json_is_valid(self, tmp_path):
        config_file = tmp_path / "config.json"
        save_config(SetupConfig(scene_name="Test"), config_file)

        data = json.loads(config_file.read_text(encoding="utf-8"))
        assert data["scene_name"] == "Test"


class TestMigrationFromEnv:
    """Migration depuis les variables d'environnement (.env)."""

    def test_missing_file_triggers_migration(self, tmp_path, monkeypatch):
        # Simuler les valeurs .env via os.getenv
        monkeypatch.setenv("OBS_SCENE", "EnvScene")
        monkeypatch.setenv("OBS_MAIN_SOURCE", "EnvMain")
        monkeypatch.setenv("OBS_CAMERA_SOURCE", "EnvCam")
        monkeypatch.setenv("OBS_TOP_RIGHT_SOURCE", "EnvOverlay")

        config_file = tmp_path / "config.json"
        config = load_config(config_file)

        assert config.scene_name == "EnvScene"
        assert config.main_source == "EnvMain"
        assert config.camera_source == "EnvCam"
        assert config.top_right_source == "EnvOverlay"

    def test_no_env_returns_defaults(self, tmp_path, monkeypatch):
        monkeypatch.delenv("OBS_SCENE", raising=False)
        monkeypatch.delenv("OBS_MAIN_SOURCE", raising=False)
        monkeypatch.delenv("OBS_CAMERA_SOURCE", raising=False)
        monkeypatch.delenv("OBS_TOP_RIGHT_SOURCE", raising=False)

        config_file = tmp_path / "config.json"
        config = load_config(config_file)

        assert config.scene_name == "OBSpilot"
        assert config.main_source == ""
