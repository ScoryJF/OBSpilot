"""Tests pour obspilot.services.auto_setup."""

from unittest.mock import MagicMock

import pytest

from obspilot.services.auto_setup import AutoSetupResult, detect_sources, run_auto_setup
from obspilot.services.setup_config import SetupConfig


def _make_obs_client(
    *,
    connected: bool = True,
    scenes: list[str] | None = None,
    inputs: list[str] | None = None,
    scene_items: list[dict] | None = None,
    create_scene_ok: bool = True,
    create_item_id: int | None = 1,
) -> MagicMock:
    """Crée un mock OBSClient configuré pour les tests."""
    client = MagicMock()
    client.is_connected = connected

    if scenes is None:
        scenes = []
    client.scene_exists.side_effect = lambda name: name in scenes
    client.get_scene_list.return_value = scenes

    if inputs is None:
        inputs = []
    client.get_input_list.return_value = inputs

    if scene_items is None:
        scene_items = []
    client.get_scene_item_list.return_value = scene_items

    client.create_scene.return_value = create_scene_ok
    client.create_scene_item.return_value = create_item_id

    return client


# --- AutoSetupResult --------------------------------------------------------

class TestAutoSetupResult:
    def test_ok_when_no_errors(self):
        result = AutoSetupResult()
        assert result.ok is True

    def test_not_ok_when_errors(self):
        result = AutoSetupResult(errors=["boom"])
        assert result.ok is False

    def test_ok_with_warnings_only(self):
        result = AutoSetupResult(warnings=["attention"])
        assert result.ok is True


# --- Scène ------------------------------------------------------------------

class TestAutoSetupScene:
    def test_scene_already_exists(self):
        client = _make_obs_client(scenes=["OBSpilot"])
        config = SetupConfig(scene_name="OBSpilot")

        result = run_auto_setup(client, config)

        assert result.ok is True
        assert result.scene_created is False
        client.create_scene.assert_not_called()

    def test_scene_created_when_missing(self):
        client = _make_obs_client(scenes=[])
        config = SetupConfig(scene_name="OBSpilot")

        result = run_auto_setup(client, config)

        assert result.ok is True
        assert result.scene_created is True
        client.create_scene.assert_called_once_with("OBSpilot")

    def test_scene_creation_failure_produces_error(self):
        client = _make_obs_client(scenes=[], create_scene_ok=False)
        config = SetupConfig(scene_name="OBSpilot")

        result = run_auto_setup(client, config)

        assert result.ok is False
        assert any("Impossible" in e for e in result.errors)


# --- Sources ----------------------------------------------------------------

class TestAutoSetupSources:
    def test_source_added_when_missing_from_scene(self):
        client = _make_obs_client(
            scenes=["OBSpilot"],
            inputs=["Webcam"],
            scene_items=[],
        )
        config = SetupConfig(scene_name="OBSpilot", camera_source="Webcam")

        result = run_auto_setup(client, config)

        assert result.ok is True
        assert "Webcam" in result.sources_added
        client.create_scene_item.assert_called_once_with("OBSpilot", "Webcam")

    def test_source_already_present_in_scene(self):
        client = _make_obs_client(
            scenes=["OBSpilot"],
            inputs=["Webcam"],
            scene_items=[{"sourceName": "Webcam", "sceneItemId": 1}],
        )
        config = SetupConfig(scene_name="OBSpilot", camera_source="Webcam")

        result = run_auto_setup(client, config)

        assert result.ok is True
        assert result.sources_added == []
        client.create_scene_item.assert_not_called()

    def test_source_missing_in_obs_produces_warning(self):
        client = _make_obs_client(
            scenes=["OBSpilot"],
            inputs=[],  # source n'existe pas dans OBS
            scene_items=[],
        )
        config = SetupConfig(scene_name="OBSpilot", camera_source="Webcam Fantôme")

        result = run_auto_setup(client, config)

        assert result.ok is True  # warning, pas error
        assert len(result.warnings) == 1
        assert "Webcam Fantôme" in result.warnings[0]
        assert result.errors == []

    def test_multiple_sources_added(self):
        client = _make_obs_client(
            scenes=["OBSpilot"],
            inputs=["MainSrc", "Webcam", "Logo"],
            scene_items=[],
        )
        config = SetupConfig(
            scene_name="OBSpilot",
            main_source="MainSrc",
            camera_source="Webcam",
            top_right_source="Logo",
        )

        result = run_auto_setup(client, config)

        assert result.ok is True
        assert len(result.sources_added) == 3
        assert client.create_scene_item.call_count == 3

    def test_create_scene_item_failure_produces_error(self):
        client = _make_obs_client(
            scenes=["OBSpilot"],
            inputs=["Webcam"],
            scene_items=[],
            create_item_id=None,
        )
        config = SetupConfig(scene_name="OBSpilot", camera_source="Webcam")

        result = run_auto_setup(client, config)

        assert result.ok is False
        assert any("Impossible" in e for e in result.errors)


# --- top_right_source optionnelle -------------------------------------------

class TestAutoSetupTopRight:
    def test_empty_top_right_is_skipped(self):
        client = _make_obs_client(
            scenes=["OBSpilot"],
            inputs=["MainSrc"],
            scene_items=[],
        )
        config = SetupConfig(
            scene_name="OBSpilot",
            main_source="MainSrc",
            top_right_source="",  # vide
        )

        result = run_auto_setup(client, config)

        assert result.ok is True
        assert result.warnings == []
        # Seul MainSrc doit être ajouté
        assert result.sources_added == ["MainSrc"]

    def test_top_right_missing_in_obs_is_warning(self):
        client = _make_obs_client(
            scenes=["OBSpilot"],
            inputs=[],
            scene_items=[],
        )
        config = SetupConfig(scene_name="OBSpilot", top_right_source="Timer")

        result = run_auto_setup(client, config)

        assert result.ok is True
        assert len(result.warnings) == 1
        assert "Timer" in result.warnings[0]


# --- Connexion OBS ----------------------------------------------------------

class TestAutoSetupConnection:
    def test_obs_not_connected_produces_error(self):
        client = _make_obs_client(connected=False)
        config = SetupConfig()

        result = run_auto_setup(client, config)

        assert result.ok is False
        assert any("non connecté" in e for e in result.errors)

    def test_empty_scene_name_produces_error(self):
        client = _make_obs_client(connected=True)
        config = SetupConfig(scene_name="")

        result = run_auto_setup(client, config)

        assert result.ok is False
        assert any("scène" in e.lower() for e in result.errors)


# --- Pas de changement de scène programme -----------------------------------

class TestAutoSetupNoSceneSwitch:
    def test_does_not_call_set_current_program_scene(self):
        client = _make_obs_client(scenes=[])
        config = SetupConfig(scene_name="OBSpilot")

        run_auto_setup(client, config)

        # Vérifier que la scène programme n'est jamais changée
        if hasattr(client, "set_current_program_scene"):
            client.set_current_program_scene.assert_not_called()


# --- detect_sources ---------------------------------------------------------

def _make_obs_client_with_kinds(
    *,
    connected: bool = True,
    inputs_by_kind: dict[str | None, list[str]] | None = None,
) -> MagicMock:
    """Mock OBSClient avec get_input_list filtrable par kind.

    get_input_list(None) retourne toutes les sources (union des kinds).
    get_input_list(kind) retourne les sources de ce kind.
    """
    client = MagicMock()
    client.is_connected = connected

    if inputs_by_kind is None:
        inputs_by_kind = {}

    # Construire la liste complète (kind=None)
    all_inputs = []
    for sources in inputs_by_kind.values():
        all_inputs.extend(sources)

    def _get_input_list(kind=None):
        if kind is None:
            return all_inputs
        return inputs_by_kind.get(kind, [])

    client.get_input_list.side_effect = _get_input_list
    return client


class TestDetectSources:
    """Détection automatique non-destructive des sources OBS."""

    def test_detects_window_capture_as_main(self):
        client = _make_obs_client_with_kinds(
            inputs_by_kind={"window_capture": ["OBSpilot - Présentation"]},
        )
        config = SetupConfig(main_source="")

        detected = detect_sources(client, config)

        assert detected.get("main_source") == "OBSpilot - Présentation"

    def test_detects_dshow_input_as_camera(self):
        client = _make_obs_client_with_kinds(
            inputs_by_kind={"dshow_input": ["Webcam HD"]},
        )
        config = SetupConfig(camera_source="")

        detected = detect_sources(client, config)

        assert detected.get("camera_source") == "Webcam HD"

    def test_does_not_overwrite_existing_valid_main(self):
        """Ne remplace pas une source existante et valide dans OBS."""
        client = _make_obs_client_with_kinds(
            inputs_by_kind={
                "window_capture": ["Mon Choix", "Autre Fenêtre"],
            },
        )
        config = SetupConfig(main_source="Mon Choix")

        detected = detect_sources(client, config)

        assert "main_source" not in detected

    def test_does_not_overwrite_existing_valid_camera(self):
        """Ne remplace pas une caméra existante et valide dans OBS."""
        client = _make_obs_client_with_kinds(
            inputs_by_kind={"dshow_input": ["Ma Webcam", "Autre Cam"]},
        )
        config = SetupConfig(camera_source="Ma Webcam")

        detected = detect_sources(client, config)

        assert "camera_source" not in detected

    def test_redetects_when_main_source_missing_in_obs(self):
        """Ré-détecte si la source configurée n'existe plus dans OBS."""
        client = _make_obs_client_with_kinds(
            inputs_by_kind={"window_capture": ["Nouvelle Fenêtre"]},
        )
        config = SetupConfig(main_source="Ancienne Source Disparue")

        detected = detect_sources(client, config)

        assert detected["main_source"] == "Nouvelle Fenêtre"

    def test_redetects_when_camera_source_missing_in_obs(self):
        """Ré-détecte la caméra si la source configurée n'existe plus."""
        client = _make_obs_client_with_kinds(
            inputs_by_kind={"dshow_input": ["Nouvelle Cam"]},
        )
        config = SetupConfig(camera_source="Vieille Webcam")

        detected = detect_sources(client, config)

        assert detected["camera_source"] == "Nouvelle Cam"

    def test_no_redetect_if_no_replacement_available(self):
        """Si la source configurée est absente et aucune alternative, pas de détection."""
        client = _make_obs_client_with_kinds(inputs_by_kind={})
        config = SetupConfig(main_source="Source Fantôme")

        detected = detect_sources(client, config)

        assert "main_source" not in detected

    def test_no_detection_when_all_fields_valid(self):
        client = _make_obs_client_with_kinds(
            inputs_by_kind={
                "window_capture": ["Existing"],
                "dshow_input": ["ExistingCam"],
            },
        )
        config = SetupConfig(main_source="Existing", camera_source="ExistingCam")

        detected = detect_sources(client, config)

        assert detected == {}

    def test_no_detection_when_no_inputs(self):
        client = _make_obs_client_with_kinds(inputs_by_kind={})
        config = SetupConfig(main_source="", camera_source="")

        detected = detect_sources(client, config)

        assert detected == {}

    def test_no_detection_when_disconnected(self):
        client = _make_obs_client_with_kinds(connected=False)
        config = SetupConfig(main_source="", camera_source="")

        detected = detect_sources(client, config)

        assert detected == {}

    def test_priority_window_capture_over_display(self):
        """window_capture est prioritaire sur display_capture pour main_source."""
        client = _make_obs_client_with_kinds(
            inputs_by_kind={
                "window_capture": ["Fenêtre App"],
                "display_capture": ["Écran 1"],
            },
        )
        config = SetupConfig(main_source="")

        detected = detect_sources(client, config)

        assert detected["main_source"] == "Fenêtre App"

    def test_fallback_to_display_capture(self):
        """Si pas de window_capture, utilise display_capture."""
        client = _make_obs_client_with_kinds(
            inputs_by_kind={
                "window_capture": [],
                "display_capture": ["Écran 1"],
            },
        )
        config = SetupConfig(main_source="")

        detected = detect_sources(client, config)

        assert detected["main_source"] == "Écran 1"

    def test_picks_first_input_when_multiple(self):
        """Prend le premier input de la liste si plusieurs disponibles."""
        client = _make_obs_client_with_kinds(
            inputs_by_kind={"dshow_input": ["Cam1", "Cam2", "Cam3"]},
        )
        config = SetupConfig(camera_source="")

        detected = detect_sources(client, config)

        assert detected["camera_source"] == "Cam1"

    def test_top_right_never_auto_detected(self):
        """top_right_source n'est jamais rempli automatiquement."""
        client = _make_obs_client_with_kinds(
            inputs_by_kind={
                "window_capture": ["Win1"],
                "dshow_input": ["Cam1"],
                "image_source": ["Logo"],
            },
        )
        config = SetupConfig(main_source="", camera_source="", top_right_source="")

        detected = detect_sources(client, config)

        assert "top_right_source" not in detected

    def test_detects_both_main_and_camera(self):
        client = _make_obs_client_with_kinds(
            inputs_by_kind={
                "window_capture": ["Présentation"],
                "dshow_input": ["Webcam"],
            },
        )
        config = SetupConfig(main_source="", camera_source="")

        detected = detect_sources(client, config)

        assert detected["main_source"] == "Présentation"
        assert detected["camera_source"] == "Webcam"
