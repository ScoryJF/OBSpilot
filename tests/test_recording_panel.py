"""Tests pour obspilot.controls.recording_panel."""

from unittest.mock import MagicMock

import pytest

from obspilot.controls.recording_panel import RecordingPanel, _parse_timecode


@pytest.fixture
def obs_client(qapp):
    """OBSClient mocké avec signaux réels simulés."""
    from PySide6.QtCore import Signal, QObject

    class FakeOBSClient(QObject):
        connected = Signal()
        disconnected = Signal()
        error = Signal(str)

        def __init__(self):
            super().__init__()
            self.is_connected = False
            self._record_status = None

        def get_record_status(self):
            return self._record_status

        def start_record(self): pass
        def pause_record(self): pass
        def resume_record(self): pass
        def stop_record(self): pass

    return FakeOBSClient()


@pytest.fixture
def panel(obs_client, qapp):
    return RecordingPanel(obs_client)


# --- Tests _parse_timecode -------------------------------------------------

class TestParseTimecode:

    def test_standard_format(self):
        assert _parse_timecode("01:23:45.678") == 5025

    def test_no_milliseconds(self):
        assert _parse_timecode("00:05:30") == 330

    def test_zero(self):
        assert _parse_timecode("00:00:00") == 0

    def test_empty(self):
        assert _parse_timecode("") is None

    def test_invalid(self):
        assert _parse_timecode("not-a-timecode") is None

    def test_partial(self):
        assert _parse_timecode("05:30") is None

    def test_hours(self):
        assert _parse_timecode("02:00:00.000") == 7200


# --- Tests sync_with_obs --------------------------------------------------

class TestSyncWithObs:

    def test_sync_detects_active_recording(self, panel, obs_client):
        """sync_with_obs détecte un enregistrement déjà actif."""
        obs_client._record_status = {
            "active": True,
            "paused": False,
            "timecode": "00:03:15.000",
        }
        panel.sync_with_obs()

        assert panel._recording is True
        assert panel._paused is False
        assert panel._elapsed_seconds == 195
        assert panel._time_label.text() == "00:03:15"
        assert panel._rec_btn.isEnabled() is False
        assert panel._pause_btn.isEnabled() is True
        assert panel._stop_btn.isEnabled() is True

    def test_sync_detects_paused_recording(self, panel, obs_client):
        """sync_with_obs détecte un enregistrement en pause."""
        obs_client._record_status = {
            "active": True,
            "paused": True,
            "timecode": "00:01:00.000",
        }
        panel.sync_with_obs()

        assert panel._recording is True
        assert panel._paused is True
        assert panel._elapsed_seconds == 60
        assert panel._pause_btn.text() == "▶ REPRENDRE"

    def test_sync_detects_stopped(self, panel, obs_client):
        """sync_with_obs détecte qu'il n'y a pas d'enregistrement."""
        # Simuler qu'on était en train d'enregistrer
        panel._recording = True
        panel._paused = False

        obs_client._record_status = {
            "active": False,
            "paused": False,
            "timecode": "00:00:00",
        }
        panel.sync_with_obs()

        assert panel._recording is False
        assert panel._rec_btn.isEnabled() is True
        assert panel._pause_btn.isEnabled() is False

    def test_sync_noop_when_no_status(self, panel, obs_client):
        """sync_with_obs ne fait rien si get_record_status retourne None."""
        panel._recording = True
        obs_client._record_status = None
        panel.sync_with_obs()
        # Pas de changement
        assert panel._recording is True

    def test_sync_updates_timecode(self, panel, obs_client):
        """sync_with_obs corrige le chrono local avec le timecode OBS."""
        panel._elapsed_seconds = 999  # valeur locale désynchronisée
        obs_client._record_status = {
            "active": True,
            "paused": False,
            "timecode": "00:10:30.500",
        }
        panel.sync_with_obs()

        assert panel._elapsed_seconds == 630
        assert panel._time_label.text() == "00:10:30"

    def test_sync_starts_chrono_if_recording(self, panel, obs_client):
        """Le chrono local démarre si OBS enregistre activement."""
        obs_client._record_status = {
            "active": True,
            "paused": False,
            "timecode": "00:00:05.000",
        }
        panel.sync_with_obs()
        assert panel._chrono_timer.isActive() is True
        panel._chrono_timer.stop()

    def test_sync_stops_chrono_if_paused(self, panel, obs_client):
        """Le chrono local s'arrête si OBS est en pause."""
        panel._chrono_timer.start()
        obs_client._record_status = {
            "active": True,
            "paused": True,
            "timecode": "00:00:10.000",
        }
        panel.sync_with_obs()
        assert panel._chrono_timer.isActive() is False


# --- Tests signaux OBS -----------------------------------------------------

class TestObsSignals:

    def test_connected_starts_sync(self, panel, obs_client):
        """Le signal connected lance la sync et le timer."""
        obs_client._record_status = {
            "active": False,
            "paused": False,
            "timecode": "00:00:00",
        }
        obs_client.connected.emit()
        assert panel._sync_timer.isActive() is True
        panel._sync_timer.stop()

    def test_disconnected_stops_sync(self, panel, obs_client):
        """Le signal disconnected arrête le timer de sync."""
        panel._sync_timer.start()
        obs_client.disconnected.emit()
        assert panel._sync_timer.isActive() is False


# --- Tests actions utilisateur ---------------------------------------------

class TestUserActions:

    def test_record_resets_chrono(self, panel):
        panel._elapsed_seconds = 100
        panel._on_record()
        assert panel._elapsed_seconds == 0
        assert panel._recording is True
        assert panel._chrono_timer.isActive() is True
        panel._chrono_timer.stop()

    def test_stop_clears_state(self, panel):
        panel._recording = True
        panel._chrono_timer.start()
        panel._on_stop()
        assert panel._recording is False
        assert panel._chrono_timer.isActive() is False

    def test_pause_toggle(self, panel):
        panel._recording = True
        panel._chrono_timer.start()

        panel._on_pause()
        assert panel._paused is True
        assert panel._chrono_timer.isActive() is False

        panel._on_pause()
        assert panel._paused is False
        assert panel._chrono_timer.isActive() is True
        panel._chrono_timer.stop()
