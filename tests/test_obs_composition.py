"""Tests pour obspilot.services.obs_composition."""

from unittest.mock import MagicMock

import pytest

from obspilot.services.obs_composition import (
    CompositionLayout,
    LayoutSlot,
    SetupCheck,
    SetupReport,
    SlotRole,
    build_layout,
    validate_obs_setup,
)


# --- build_layout -----------------------------------------------------------

class TestBuildLayout:

    def test_content_width(self):
        layout = build_layout(1920, 1080)
        assert layout.content_width == 1920 - 300

    def test_main_slot_position(self):
        layout = build_layout(1920, 1080, main_source="Slides")
        slot = layout.get_slot(SlotRole.MAIN_CONTENT)
        assert slot is not None
        assert slot.x == 0
        assert slot.y == 0
        assert slot.width == 1620
        assert slot.height == 1080
        assert slot.source_name == "Slides"

    def test_camera_slot_in_right_column(self):
        layout = build_layout(1920, 1080, camera_source="Cam1")
        slot = layout.get_slot(SlotRole.CAMERA)
        assert slot is not None
        assert slot.x >= 1620
        assert slot.x + slot.width <= 1920
        assert slot.source_name == "Cam1"

    def test_camera_slot_bottom(self):
        layout = build_layout(1920, 1080, camera_bottom_margin=40)
        slot = layout.get_slot(SlotRole.CAMERA)
        assert slot.y + slot.height + 40 == 1080

    def test_camera_aspect_ratio(self):
        layout = build_layout(1920, 1080, camera_width=280)
        slot = layout.get_slot(SlotRole.CAMERA)
        assert slot.width == 280
        assert slot.height == int(280 * 9 / 16)

    def test_camera_centered_in_column(self):
        layout = build_layout(1920, 1080, right_column_width=300, camera_width=280)
        slot = layout.get_slot(SlotRole.CAMERA)
        margin_left = slot.x - layout.content_width
        margin_right = layout.canvas_width - (slot.x + slot.width)
        assert margin_left == margin_right

    def test_top_right_zone_exists(self):
        layout = build_layout(1920, 1080)
        slot = layout.get_slot(SlotRole.TOP_RIGHT)
        assert slot is not None
        assert slot.y == 0
        camera = layout.get_slot(SlotRole.CAMERA)
        assert slot.height == camera.y

    def test_720p(self):
        layout = build_layout(1280, 720)
        assert layout.content_width == 980
        assert layout.get_slot(SlotRole.MAIN_CONTENT).width == 980

    def test_custom_column_width(self):
        layout = build_layout(1920, 1080, right_column_width=400)
        assert layout.content_width == 1520

    def test_three_slots_minimum(self):
        """Au moins 3 slots : main, camera, top_right."""
        layout = build_layout(1920, 1080)
        assert len(layout.slots) >= 3

    def test_get_slot_missing_role(self):
        layout = build_layout(1920, 1080)
        assert layout.get_slot(SlotRole.MID_RIGHT) is None

    def test_no_source_names_by_default(self):
        layout = build_layout(1920, 1080)
        main = layout.get_slot(SlotRole.MAIN_CONTENT)
        cam = layout.get_slot(SlotRole.CAMERA)
        assert main.source_name == ""
        assert cam.source_name == ""


# --- SetupReport -----------------------------------------------------------

class TestSetupReport:

    def test_all_ok(self):
        report = SetupReport(checks=[
            SetupCheck(True, "OBS connecté"),
            SetupCheck(True, "Scène trouvée"),
        ])
        assert report.all_ok is True
        assert report.errors == []

    def test_has_errors(self):
        report = SetupReport(checks=[
            SetupCheck(True, "OBS connecté"),
            SetupCheck(False, "Scène introuvable"),
        ])
        assert report.all_ok is False
        assert len(report.errors) == 1

    def test_summary_ok(self):
        report = SetupReport(checks=[SetupCheck(True, "OK")])
        assert "OK" in report.summary

    def test_summary_errors(self):
        report = SetupReport(checks=[
            SetupCheck(False, "A"),
            SetupCheck(False, "B"),
        ])
        assert "2 problèmes" in report.summary

    def test_summary_single_error(self):
        report = SetupReport(checks=[SetupCheck(False, "X")])
        assert "1 problème" in report.summary


# --- validate_obs_setup -----------------------------------------------------

class TestValidateObsSetup:

    @pytest.fixture
    def obs_client(self):
        client = MagicMock()
        client.is_connected = True
        client.get_scene_list.return_value = ["OBSpilot", "Autre"]
        client.scene_exists.side_effect = lambda s: s in ["OBSpilot", "Autre"]
        client.get_scene_item_list.return_value = [
            {"sceneItemId": 1, "sourceName": "OBSpilot - Présentation"},
            {"sceneItemId": 2, "sourceName": "Webcam"},
        ]
        return client

    def test_all_ok(self, obs_client):
        report = validate_obs_setup(
            obs_client, "OBSpilot", "OBSpilot - Présentation", "Webcam",
        )
        assert report.all_ok is True

    def test_not_connected(self, obs_client):
        obs_client.is_connected = False
        report = validate_obs_setup(obs_client, "OBSpilot")
        assert report.all_ok is False
        assert "non connecté" in report.errors[0]

    def test_empty_scene_name(self, obs_client):
        report = validate_obs_setup(obs_client, "")
        assert report.all_ok is False
        assert "Aucun nom" in report.errors[0]

    def test_scene_not_found(self, obs_client):
        report = validate_obs_setup(obs_client, "Inexistante")
        assert report.all_ok is False
        assert "introuvable" in report.errors[0]

    def test_main_source_missing(self, obs_client):
        report = validate_obs_setup(
            obs_client, "OBSpilot", "Source Fantôme", "",
        )
        assert report.all_ok is False
        assert "absente" in report.errors[0]

    def test_camera_source_missing(self, obs_client):
        report = validate_obs_setup(
            obs_client, "OBSpilot", "", "Cam Fantôme",
        )
        assert report.all_ok is False
        assert "absente" in report.errors[0]

    def test_both_sources_missing(self, obs_client):
        report = validate_obs_setup(
            obs_client, "OBSpilot", "A", "B",
        )
        assert len(report.errors) == 2

    def test_no_sources_configured(self, obs_client):
        """Si aucune source n'est configurée, la scène suffit."""
        report = validate_obs_setup(obs_client, "OBSpilot", "", "")
        assert report.all_ok is True

    def test_only_main_source(self, obs_client):
        report = validate_obs_setup(
            obs_client, "OBSpilot", "OBSpilot - Présentation", "",
        )
        assert report.all_ok is True

    def test_only_camera_source(self, obs_client):
        report = validate_obs_setup(
            obs_client, "OBSpilot", "", "Webcam",
        )
        assert report.all_ok is True

    def test_check_count_full_setup(self, obs_client):
        """Avec scène + 2 sources : au moins 4 checks."""
        report = validate_obs_setup(
            obs_client, "OBSpilot", "OBSpilot - Présentation", "Webcam",
        )
        assert len(report.checks) >= 4
