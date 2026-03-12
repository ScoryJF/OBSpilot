"""Tests pour obspilot.obs_client (avec mocks)."""

from unittest.mock import MagicMock, patch

import pytest

from obspilot.obs_client import OBSClient


@pytest.fixture
def client(qapp):
    return OBSClient()


def test_initial_state(client):
    """Le client est déconnecté par défaut."""
    assert client.is_connected is False


def test_connect_success(client, qtbot):
    """La connexion réussie émet le signal connected."""
    with patch("obspilot.obs_client.obs.ReqClient") as mock_req:
        mock_req.return_value = MagicMock()
        with qtbot.waitSignal(client.connected, timeout=1000):
            client.connect("localhost", 4455, "test")
    assert client.is_connected is True


def test_connect_failure(client, qtbot):
    """La connexion échouée émet le signal error."""
    with patch("obspilot.obs_client.obs.ReqClient", side_effect=ConnectionError("refused")):
        with qtbot.waitSignal(client.error, timeout=1000):
            client.connect("localhost", 4455, "wrong")
    assert client.is_connected is False


def test_disconnect(client, qtbot):
    """La déconnexion émet le signal disconnected."""
    with patch("obspilot.obs_client.obs.ReqClient") as mock_req:
        mock_client = MagicMock()
        mock_req.return_value = mock_client
        client.connect("localhost", 4455, "test")

    with qtbot.waitSignal(client.disconnected, timeout=1000):
        client.disconnect()
    assert client.is_connected is False


def test_start_record(client):
    """start_record appelle le client OBS."""
    mock = MagicMock()
    client._client = mock
    client.start_record()
    mock.start_record.assert_called_once()


def test_stop_record(client):
    """stop_record appelle le client OBS."""
    mock = MagicMock()
    client._client = mock
    client.stop_record()
    mock.stop_record.assert_called_once()


def test_get_record_status_disconnected(client):
    """get_record_status retourne None si déconnecté."""
    assert client.get_record_status() is None


def test_get_scene_list_disconnected(client):
    """get_scene_list retourne une liste vide si déconnecté."""
    assert client.get_scene_list() == []
