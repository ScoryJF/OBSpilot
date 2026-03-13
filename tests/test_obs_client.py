"""Tests pour obspilot.obs_client (avec mocks)."""

from unittest.mock import MagicMock, patch

import pytest

from obspilot.obs_client import OBSClient, _RECONNECT_INTERVAL_MS


@pytest.fixture
def client(qapp):
    return OBSClient()


@pytest.fixture
def connected_client(client, qtbot):
    """Client connecté avec des params mémorisés."""
    with patch("obspilot.obs_client.obs.ReqClient") as mock_req:
        mock_req.return_value = MagicMock()
        with qtbot.waitSignal(client.connected, timeout=1000):
            client.connect("localhost", 4455, "test")
    return client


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


def test_get_input_list_disconnected(client):
    """get_input_list retourne une liste vide si déconnecté."""
    assert client.get_input_list() == []


def test_get_input_list_returns_names(connected_client):
    """get_input_list retourne les noms des inputs."""
    mock_resp = MagicMock()
    mock_resp.inputs = [
        {"inputName": "Webcam", "inputKind": "dshow_input"},
        {"inputName": "Micro", "inputKind": "wasapi_input_capture"},
    ]
    connected_client._client.get_input_list.return_value = mock_resp
    result = connected_client.get_input_list()
    assert result == ["Webcam", "Micro"]


def test_get_input_list_with_kind_filter(connected_client):
    """get_input_list transmet le filtre kind à OBS."""
    mock_resp = MagicMock()
    mock_resp.inputs = [{"inputName": "Webcam", "inputKind": "dshow_input"}]
    connected_client._client.get_input_list.return_value = mock_resp
    result = connected_client.get_input_list(kind="dshow_input")
    connected_client._client.get_input_list.assert_called_once_with("dshow_input")
    assert result == ["Webcam"]


def test_get_input_list_connection_lost(connected_client, qtbot):
    """get_input_list détecte une perte de connexion."""
    connected_client._client.get_input_list.side_effect = ConnectionError("lost")
    with qtbot.waitSignal(connected_client.disconnected, timeout=1000):
        result = connected_client.get_input_list()
    assert result == []
    assert connected_client.auto_reconnect_active is True
    connected_client._stop_reconnect()


# --- Reconnexion automatique -----------------------------------------------

class TestAutoReconnect:

    def test_no_reconnect_on_initial_state(self, client):
        """Pas de reconnexion active au démarrage."""
        assert client.auto_reconnect_active is False
        assert client._last_params is None

    def test_params_stored_on_connect(self, connected_client):
        """Les paramètres sont mémorisés après une connexion réussie."""
        assert connected_client._last_params == ("localhost", 4455, "test")

    def test_params_cleared_on_voluntary_disconnect(self, connected_client, qtbot):
        """disconnect() efface les paramètres (pas de reconnexion)."""
        with qtbot.waitSignal(connected_client.disconnected, timeout=1000):
            connected_client.disconnect()
        assert connected_client._last_params is None
        assert connected_client.auto_reconnect_active is False

    def test_reconnect_starts_on_connection_lost(self, connected_client, qtbot):
        """La perte de connexion lance le timer de reconnexion."""
        with qtbot.waitSignal(connected_client.disconnected, timeout=1000):
            connected_client._handle_connection_lost()
        assert connected_client.is_connected is False
        assert connected_client.auto_reconnect_active is True
        # Les params sont conservés pour la reconnexion
        assert connected_client._last_params == ("localhost", 4455, "test")
        # Cleanup
        connected_client._stop_reconnect()

    def test_reconnect_stops_on_success(self, connected_client, qtbot):
        """La reconnexion réussie arrête le timer."""
        connected_client._handle_connection_lost()
        assert connected_client.auto_reconnect_active is True

        with patch("obspilot.obs_client.obs.ReqClient") as mock_req:
            mock_req.return_value = MagicMock()
            with qtbot.waitSignal(connected_client.connected, timeout=1000):
                connected_client._attempt_reconnect()

        assert connected_client.is_connected is True
        assert connected_client.auto_reconnect_active is False

    def test_reconnect_continues_on_failure(self, connected_client):
        """La reconnexion échouée laisse le timer actif."""
        connected_client._handle_connection_lost()

        with patch("obspilot.obs_client.obs.ReqClient",
                    side_effect=ConnectionError("refused")):
            connected_client._attempt_reconnect()

        assert connected_client.is_connected is False
        assert connected_client.auto_reconnect_active is True
        # Cleanup
        connected_client._stop_reconnect()

    def test_no_reconnect_on_first_connect_failure(self, client):
        """Un échec de première connexion ne lance pas de reconnexion."""
        with patch("obspilot.obs_client.obs.ReqClient",
                    side_effect=ConnectionError("refused")):
            client.connect("localhost", 4455, "wrong")
        assert client.auto_reconnect_active is False

    def test_voluntary_disconnect_stops_reconnect(self, connected_client, qtbot):
        """disconnect() arrête une reconnexion en cours."""
        connected_client._handle_connection_lost()
        assert connected_client.auto_reconnect_active is True

        connected_client.disconnect()
        assert connected_client.auto_reconnect_active is False
        assert connected_client._last_params is None

    def test_new_connect_stops_reconnect(self, connected_client):
        """Un nouveau connect() arrête une reconnexion en cours."""
        connected_client._handle_connection_lost()
        assert connected_client.auto_reconnect_active is True

        with patch("obspilot.obs_client.obs.ReqClient") as mock_req:
            mock_req.return_value = MagicMock()
            connected_client.connect("other-host", 4455, "pwd")

        assert connected_client.auto_reconnect_active is False
        assert connected_client._last_params == ("other-host", 4455, "pwd")

    def test_handle_connection_lost_idempotent(self, connected_client, qtbot):
        """Appeler _handle_connection_lost deux fois n'émet qu'un signal."""
        signals = []
        connected_client.disconnected.connect(lambda: signals.append(1))

        connected_client._handle_connection_lost()
        connected_client._handle_connection_lost()  # _client déjà None

        assert len(signals) == 1
        connected_client._stop_reconnect()


class TestScreenshot:

    def test_get_screenshot_passes_quality(self, connected_client):
        """get_screenshot inclut toujours quality=-1 (requis obsws-python >= 1.8)."""
        mock_resp = MagicMock()
        mock_resp.image_data = "data:image/png;base64,iVBORw0KGgo="
        connected_client._client.get_source_screenshot.return_value = mock_resp

        connected_client.get_screenshot("TestSource", 640, 360)

        connected_client._client.get_source_screenshot.assert_called_once_with(
            name="TestSource",
            img_format="png",
            width=640,
            height=360,
            quality=-1,
        )

    def test_get_screenshot_returns_bytes(self, connected_client):
        """get_screenshot retourne les bytes PNG décodés."""
        import base64
        png_data = b"\x89PNG_fake"
        b64 = base64.b64encode(png_data).decode()
        mock_resp = MagicMock()
        mock_resp.image_data = f"data:image/png;base64,{b64}"
        connected_client._client.get_source_screenshot.return_value = mock_resp

        result = connected_client.get_screenshot("Src")
        assert result == png_data

    def test_get_screenshot_disconnected(self, client):
        """get_screenshot retourne None et set l'erreur si déconnecté."""
        result = client.get_screenshot("Src")
        assert result is None
        assert client._last_screenshot_error == "OBS non connecté"

    def test_get_screenshot_connection_lost(self, connected_client, qtbot):
        """get_screenshot détecte une perte de connexion."""
        connected_client._client.get_source_screenshot.side_effect = ConnectionError("lost")
        with qtbot.waitSignal(connected_client.disconnected, timeout=1000):
            result = connected_client.get_screenshot("Src")
        assert result is None
        assert connected_client._last_screenshot_error == "Connexion OBS perdue"
        assert connected_client.is_connected is False
        connected_client._stop_reconnect()

    def test_get_screenshot_source_not_found(self, connected_client):
        """get_screenshot signale une source introuvable."""
        connected_client._client.get_source_screenshot.side_effect = RuntimeError(
            "No source was found by the name of BadSrc"
        )
        result = connected_client.get_screenshot("BadSrc")
        assert result is None
        assert "introuvable" in connected_client._last_screenshot_error
        assert "BadSrc" in connected_client._last_screenshot_error

    def test_get_screenshot_api_error(self, connected_client):
        """get_screenshot signale une erreur API générique."""
        connected_client._client.get_source_screenshot.side_effect = TypeError("missing arg")
        result = connected_client.get_screenshot("Src")
        assert result is None
        assert "Impossible" in connected_client._last_screenshot_error

    def test_get_screenshot_clears_error_on_success(self, connected_client):
        """get_screenshot efface l'erreur précédente en cas de succès."""
        connected_client._last_screenshot_error = "ancienne erreur"

        mock_resp = MagicMock()
        mock_resp.image_data = "data:image/png;base64,iVBORw0KGgo="
        connected_client._client.get_source_screenshot.return_value = mock_resp

        connected_client.get_screenshot("Src")
        assert connected_client._last_screenshot_error is None

    def test_request_screenshot_emits_error(self, connected_client, qtbot):
        """request_screenshot émet error si la capture échoue."""
        connected_client._client.get_source_screenshot.side_effect = TypeError("bad")
        with qtbot.waitSignal(connected_client.error, timeout=1000) as blocker:
            connected_client.request_screenshot("Src")
        assert "Impossible" in blocker.args[0]


class TestConnectionLossDetection:

    def test_get_record_status_detects_connection_error(self, connected_client, qtbot):
        """get_record_status détecte une perte de connexion."""
        connected_client._client.get_record_status.side_effect = ConnectionError("lost")
        with qtbot.waitSignal(connected_client.disconnected, timeout=1000):
            result = connected_client.get_record_status()
        assert result is None
        assert connected_client.is_connected is False
        assert connected_client.auto_reconnect_active is True
        connected_client._stop_reconnect()

    def test_get_current_scene_detects_connection_error(self, connected_client, qtbot):
        """get_current_scene détecte une perte de connexion."""
        connected_client._client.get_current_program_scene.side_effect = OSError("broken")
        with qtbot.waitSignal(connected_client.disconnected, timeout=1000):
            result = connected_client.get_current_scene()
        assert result is None
        assert connected_client.auto_reconnect_active is True
        connected_client._stop_reconnect()

    def test_get_scene_list_detects_connection_error(self, connected_client, qtbot):
        """get_scene_list détecte une perte de connexion."""
        connected_client._client.get_scene_list.side_effect = ConnectionError("reset")
        with qtbot.waitSignal(connected_client.disconnected, timeout=1000):
            result = connected_client.get_scene_list()
        assert result == []
        assert connected_client.auto_reconnect_active is True
        connected_client._stop_reconnect()

    def test_non_connection_error_no_reconnect(self, connected_client):
        """Une erreur OBS normale ne déclenche pas de reconnexion."""
        connected_client._client.get_record_status.side_effect = RuntimeError("obs error")
        result = connected_client.get_record_status()
        assert result is None
        assert connected_client.is_connected is True
        assert connected_client.auto_reconnect_active is False


class TestIsConnectionError:

    def test_connection_error(self, client):
        assert client._is_connection_error(ConnectionError("x")) is True

    def test_os_error(self, client):
        assert client._is_connection_error(OSError("x")) is True

    def test_broken_pipe(self, client):
        assert client._is_connection_error(BrokenPipeError("x")) is True

    def test_websocket_in_name(self, client):
        class WebSocketClosedError(Exception):
            pass
        assert client._is_connection_error(WebSocketClosedError("x")) is True

    def test_runtime_error_not_connection(self, client):
        assert client._is_connection_error(RuntimeError("x")) is False

    def test_value_error_not_connection(self, client):
        assert client._is_connection_error(ValueError("x")) is False
