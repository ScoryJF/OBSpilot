"""Tests pour obspilot.services.obs_composition.

Architecture testée :
- Les layouts calculés ciblent le canvas OBS réel (pas la preview)
- La composition s'applique aux scene items OBS via WebSocket
- Preview OBSpilot ≠ rendu final OBS
"""

from unittest.mock import MagicMock

import pytest

from obspilot.models.session import LayoutMode
from obspilot.services.obs_composition import (
    SetupCheck,
    SetupReport,
    SlotRole,
    apply_scene_layout,
    compute_scene_layout,
    validate_obs_setup,
)

# --- compute_scene_layout ---------------------------------------------------

class TestComputeSceneLayout:
    """Les layouts ciblent le canvas OBS, pas la preview interne."""

    def test_content_full_main_visible(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.CONTENT_FULL)
        main = layout.get_slot(SlotRole.MAIN_CONTENT)
        assert main is not None
        assert main.visible is True
        assert main.width == 1920
        assert main.height == 1080

    def test_content_full_camera_hidden(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.CONTENT_FULL)
        cam = layout.get_slot(SlotRole.CAMERA)
        assert cam is not None
        assert cam.visible is False

    def test_camera_full_camera_visible(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_FULL)
        cam = layout.get_slot(SlotRole.CAMERA)
        assert cam is not None
        assert cam.visible is True
        assert cam.width == 1920
        assert cam.height == 1080

    def test_camera_full_main_hidden(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_FULL)
        main = layout.get_slot(SlotRole.MAIN_CONTENT)
        assert main is not None
        assert main.visible is False

    def test_camera_corner_both_visible(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_CORNER)
        main = layout.get_slot(SlotRole.MAIN_CONTENT)
        cam = layout.get_slot(SlotRole.CAMERA)
        assert main.visible is True
        assert cam.visible is True

    def test_camera_corner_main_in_content_area(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_CORNER)
        main = layout.get_slot(SlotRole.MAIN_CONTENT)
        assert main.x == 0
        assert main.y == 0
        assert main.width == 1920 - 300  # canvas - right column
        assert main.height == 1080

    def test_camera_corner_camera_in_right_column(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_CORNER)
        cam = layout.get_slot(SlotRole.CAMERA)
        content_width = 1920 - 300
        assert cam.x >= content_width
        assert cam.x + cam.width <= 1920

    def test_camera_corner_camera_aspect_ratio(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_CORNER,
                                      camera_width=280)
        cam = layout.get_slot(SlotRole.CAMERA)
        assert cam.width == 280
        assert cam.height == int(280 * 9 / 16)

    def test_camera_corner_camera_bottom_aligned(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_CORNER,
                                      camera_bottom_margin=40)
        cam = layout.get_slot(SlotRole.CAMERA)
        assert cam.y + cam.height + 40 == 1080

    def test_camera_corner_camera_centered_in_column(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_CORNER,
                                      right_column_width=300, camera_width=280)
        cam = layout.get_slot(SlotRole.CAMERA)
        content_width = 1920 - 300
        margin_left = cam.x - content_width
        margin_right = 1920 - (cam.x + cam.width)
        assert margin_left == margin_right

    def test_camera_corner_top_right_zone(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_CORNER)
        top_right = layout.get_slot(SlotRole.TOP_RIGHT)
        assert top_right is not None
        assert top_right.y == 0
        cam = layout.get_slot(SlotRole.CAMERA)
        assert top_right.height == cam.y

    def test_split_both_visible(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.SPLIT_50_50)
        main = layout.get_slot(SlotRole.MAIN_CONTENT)
        cam = layout.get_slot(SlotRole.CAMERA)
        assert main.visible is True
        assert cam.visible is True

    def test_split_camera_left_main_right(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.SPLIT_50_50)
        cam = layout.get_slot(SlotRole.CAMERA)
        main = layout.get_slot(SlotRole.MAIN_CONTENT)
        assert cam.x == 0
        assert cam.width == 960
        assert main.x == 960
        assert main.width == 960

    def test_source_names_propagated(self):
        layout = compute_scene_layout(
            1920, 1080, LayoutMode.CAMERA_CORNER,
            main_source="Slides", camera_source="Cam1",
        )
        main = layout.get_slot(SlotRole.MAIN_CONTENT)
        cam = layout.get_slot(SlotRole.CAMERA)
        assert main.source_name == "Slides"
        assert cam.source_name == "Cam1"

    def test_720p_canvas(self):
        layout = compute_scene_layout(1280, 720, LayoutMode.CAMERA_CORNER)
        main = layout.get_slot(SlotRole.MAIN_CONTENT)
        assert main.width == 1280 - 300

    def test_custom_column_width(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_CORNER,
                                      right_column_width=400)
        main = layout.get_slot(SlotRole.MAIN_CONTENT)
        assert main.width == 1520

    def test_get_slot_missing_role(self):
        layout = compute_scene_layout(1920, 1080, LayoutMode.CONTENT_FULL)
        assert layout.get_slot(SlotRole.MID_RIGHT) is None


# --- TOP_RIGHT slot ---------------------------------------------------------

class TestTopRightSlot:
    """Slot TOP_RIGHT : 3e item de scène OBS dans la colonne droite."""

    def test_top_right_present_in_all_modes(self):
        """Chaque mode produit un slot TOP_RIGHT."""
        for mode in LayoutMode:
            layout = compute_scene_layout(1920, 1080, mode,
                                          top_right_source="Logo")
            assert layout.get_slot(SlotRole.TOP_RIGHT) is not None

    def test_top_right_visible_only_in_camera_corner(self):
        """TOP_RIGHT n'est visible qu'en mode CAMERA_CORNER (avec source)."""
        for mode in LayoutMode:
            layout = compute_scene_layout(1920, 1080, mode,
                                          top_right_source="Logo")
            tr = layout.get_slot(SlotRole.TOP_RIGHT)
            if mode == LayoutMode.CAMERA_CORNER:
                assert tr.visible is True
            else:
                assert tr.visible is False

    def test_top_right_hidden_without_source(self):
        """TOP_RIGHT masqué si aucune source configurée, même en CAMERA_CORNER."""
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_CORNER,
                                      top_right_source="")
        tr = layout.get_slot(SlotRole.TOP_RIGHT)
        assert tr.visible is False

    def test_top_right_above_camera(self):
        """TOP_RIGHT est positionné au-dessus de la caméra."""
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_CORNER,
                                      top_right_source="Logo")
        tr = layout.get_slot(SlotRole.TOP_RIGHT)
        cam = layout.get_slot(SlotRole.CAMERA)
        assert tr.y == 0
        assert tr.height == cam.y
        assert tr.x == cam.x

    def test_top_right_same_width_as_camera(self):
        """TOP_RIGHT a la même largeur que la caméra."""
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_CORNER,
                                      top_right_source="Logo", camera_width=280)
        tr = layout.get_slot(SlotRole.TOP_RIGHT)
        cam = layout.get_slot(SlotRole.CAMERA)
        assert tr.width == cam.width

    def test_top_right_source_name(self):
        """TOP_RIGHT porte le nom de source configuré."""
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_CORNER,
                                      top_right_source="Timer")
        tr = layout.get_slot(SlotRole.TOP_RIGHT)
        assert tr.source_name == "Timer"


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


# --- apply_scene_layout -----------------------------------------------------

class TestApplySceneLayout:
    """La composition s'applique aux scene items OBS, pas à la preview."""

    @pytest.fixture
    def obs_client(self):
        client = MagicMock()
        client.is_connected = True
        client.scene_exists.return_value = True
        client.get_video_settings.return_value = {
            "base_width": 1920, "base_height": 1080,
            "output_width": 1920, "output_height": 1080,
        }
        # IDs distincts pour main et camera
        client.get_scene_item_id.side_effect = lambda scene, name: {
            "Slides": 1,
            "Cam1": 2,
        }.get(name)
        client.set_scene_item_transform.return_value = True
        client.set_scene_item_enabled.return_value = True
        return client

    def test_content_full_hides_camera(self, obs_client):
        apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                           LayoutMode.CONTENT_FULL)
        # Camera doit être désactivée
        obs_client.set_scene_item_enabled.assert_any_call("OBSpilot", 2, False)

    def test_content_full_shows_main(self, obs_client):
        apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                           LayoutMode.CONTENT_FULL)
        obs_client.set_scene_item_enabled.assert_any_call("OBSpilot", 1, True)

    def test_camera_full_hides_main(self, obs_client):
        apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                           LayoutMode.CAMERA_FULL)
        obs_client.set_scene_item_enabled.assert_any_call("OBSpilot", 1, False)

    def test_camera_full_shows_camera(self, obs_client):
        apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                           LayoutMode.CAMERA_FULL)
        obs_client.set_scene_item_enabled.assert_any_call("OBSpilot", 2, True)

    def test_camera_corner_positions_both(self, obs_client):
        result = apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                                    LayoutMode.CAMERA_CORNER)
        assert result is True
        # Deux items positionnés
        assert obs_client.set_scene_item_transform.call_count == 2

    def test_camera_corner_main_transform(self, obs_client):
        apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                           LayoutMode.CAMERA_CORNER)
        # Trouver l'appel pour main (item_id=1)
        main_call = [c for c in obs_client.set_scene_item_transform.call_args_list
                     if c[0][1] == 1][0]
        transform = main_call[0][2]
        assert transform["positionX"] == 0.0
        assert transform["positionY"] == 0.0
        assert transform["boundsWidth"] == float(1920 - 300)

    def test_camera_corner_camera_in_right_column(self, obs_client):
        apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                           LayoutMode.CAMERA_CORNER)
        cam_call = [c for c in obs_client.set_scene_item_transform.call_args_list
                    if c[0][1] == 2][0]
        transform = cam_call[0][2]
        assert transform["positionX"] >= 1920 - 300

    def test_split_positions_both(self, obs_client):
        result = apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                                    LayoutMode.SPLIT_50_50)
        assert result is True
        assert obs_client.set_scene_item_transform.call_count == 2

    def test_returns_true_on_success(self, obs_client):
        result = apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                                    LayoutMode.CONTENT_FULL)
        assert result is True

    def test_not_connected(self, obs_client):
        obs_client.is_connected = False
        result = apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                                    LayoutMode.CONTENT_FULL)
        assert result is False

    def test_scene_not_found(self, obs_client):
        obs_client.scene_exists.return_value = False
        result = apply_scene_layout(obs_client, "Nope", "Slides", "Cam1",
                                    LayoutMode.CONTENT_FULL)
        assert result is False

    def test_empty_scene_name(self, obs_client):
        result = apply_scene_layout(obs_client, "", "Slides", "Cam1",
                                    LayoutMode.CONTENT_FULL)
        assert result is False

    def test_no_video_settings(self, obs_client):
        obs_client.get_video_settings.return_value = None
        result = apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                                    LayoutMode.CONTENT_FULL)
        assert result is False

    def test_transform_uses_bounds(self, obs_client):
        apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                           LayoutMode.CAMERA_FULL)
        cam_call = [c for c in obs_client.set_scene_item_transform.call_args_list
                    if c[0][1] == 2][0]
        transform = cam_call[0][2]
        assert transform["boundsType"] == "OBS_BOUNDS_SCALE_INNER"

    def test_hidden_item_not_transformed(self, obs_client):
        """Un item masqué ne reçoit pas de transform (optimisation)."""
        apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                           LayoutMode.CONTENT_FULL)
        # Camera (id=2) est hidden → set_scene_item_enabled appelé mais pas transform
        cam_transforms = [c for c in obs_client.set_scene_item_transform.call_args_list
                          if c[0][1] == 2]
        assert len(cam_transforms) == 0

    def test_no_camera_source_still_works(self, obs_client):
        """Sans source caméra, seul le contenu est positionné."""
        result = apply_scene_layout(obs_client, "OBSpilot", "Slides", "",
                                    LayoutMode.CONTENT_FULL)
        assert result is True

    def test_no_main_source_still_works(self, obs_client):
        """Sans source principale, seule la caméra est positionnée."""
        result = apply_scene_layout(obs_client, "OBSpilot", "", "Cam1",
                                    LayoutMode.CAMERA_FULL)
        assert result is True


# --- apply_scene_layout avec TOP_RIGHT -------------------------------------

class TestApplySceneLayoutTopRight:
    """TOP_RIGHT piloté comme vrai item de scène OBS."""

    @pytest.fixture
    def obs_client(self):
        client = MagicMock()
        client.is_connected = True
        client.scene_exists.return_value = True
        client.get_video_settings.return_value = {
            "base_width": 1920, "base_height": 1080,
            "output_width": 1920, "output_height": 1080,
        }
        client.get_scene_item_id.side_effect = lambda scene, name: {
            "Slides": 1,
            "Cam1": 2,
            "Logo": 3,
        }.get(name)
        client.set_scene_item_transform.return_value = True
        client.set_scene_item_enabled.return_value = True
        return client

    def test_top_right_positioned_in_camera_corner(self, obs_client):
        """TOP_RIGHT reçoit un transform en mode CAMERA_CORNER."""
        apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                           LayoutMode.CAMERA_CORNER, top_right_source="Logo")
        # 3 items positionnés (main, cam, top_right)
        assert obs_client.set_scene_item_transform.call_count == 3

    def test_top_right_hidden_in_content_full(self, obs_client):
        """TOP_RIGHT masqué en mode CONTENT_FULL."""
        apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                           LayoutMode.CONTENT_FULL, top_right_source="Logo")
        obs_client.set_scene_item_enabled.assert_any_call("OBSpilot", 3, False)

    def test_top_right_hidden_in_camera_full(self, obs_client):
        """TOP_RIGHT masqué en mode CAMERA_FULL."""
        apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                           LayoutMode.CAMERA_FULL, top_right_source="Logo")
        obs_client.set_scene_item_enabled.assert_any_call("OBSpilot", 3, False)

    def test_top_right_hidden_in_split(self, obs_client):
        """TOP_RIGHT masqué en mode SPLIT_50_50."""
        apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                           LayoutMode.SPLIT_50_50, top_right_source="Logo")
        obs_client.set_scene_item_enabled.assert_any_call("OBSpilot", 3, False)

    def test_no_top_right_source_no_calls(self, obs_client):
        """Sans source TOP_RIGHT, pas d'appels OBS pour ce slot."""
        apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                           LayoutMode.CAMERA_CORNER)
        # Seuls main et cam reçoivent des appels
        item_ids = {c[0][1] for c in obs_client.set_scene_item_enabled.call_args_list}
        assert 3 not in item_ids

    def test_three_sources_coexist(self, obs_client):
        """Main + Camera + TOP_RIGHT coexistent dans CAMERA_CORNER."""
        result = apply_scene_layout(obs_client, "OBSpilot", "Slides", "Cam1",
                                    LayoutMode.CAMERA_CORNER,
                                    top_right_source="Logo")
        assert result is True
        # 3 enables (all True in CAMERA_CORNER)
        enabled_calls = [c for c in obs_client.set_scene_item_enabled.call_args_list
                         if c[0][2] is True]
        assert len(enabled_calls) == 3


# --- Distinction preview / rendu OBS ----------------------------------------

class TestPreviewVsRender:
    """Vérifie que la composition cible bien la scène OBS, pas la preview."""

    def test_layout_targets_obs_canvas(self):
        """Les dimensions du layout correspondent au canvas OBS."""
        layout = compute_scene_layout(1920, 1080, LayoutMode.CAMERA_CORNER)
        assert layout.canvas_width == 1920
        assert layout.canvas_height == 1080

    def test_layout_slot_has_visibility(self):
        """Chaque slot indique explicitement sa visibilité."""
        layout = compute_scene_layout(1920, 1080, LayoutMode.CONTENT_FULL)
        for slot in layout.slots:
            assert isinstance(slot.visible, bool)

    def test_hidden_slot_is_explicit(self):
        """Un item masqué a visible=False, pas juste des dimensions nulles."""
        layout = compute_scene_layout(1920, 1080, LayoutMode.CONTENT_FULL)
        cam = layout.get_slot(SlotRole.CAMERA)
        assert cam.visible is False

    def test_all_modes_produce_all_slots(self):
        """Chaque mode produit un slot main, camera et top_right."""
        for mode in LayoutMode:
            layout = compute_scene_layout(1920, 1080, mode)
            assert layout.get_slot(SlotRole.MAIN_CONTENT) is not None
            assert layout.get_slot(SlotRole.CAMERA) is not None
            assert layout.get_slot(SlotRole.TOP_RIGHT) is not None
