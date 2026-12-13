from unittest import mock

import pytest
import requests

from conftest import _api_is_ready, _wait_server


def _http_response(status, text):
    response = mock.MagicMock()
    response.__enter__.return_value = response
    response.status_code = status
    response.text = text
    return response


def test_open_port_does_not_mean_routes_are_ready(tmp_path):
    process = mock.Mock()
    process.poll.return_value = None
    responses = [
        _http_response(404, "Not Found"),
        _http_response(404, "Not Found"),
        _http_response(200, "2"),
    ]
    with (
        mock.patch("conftest.requests.post", side_effect=responses) as post,
        mock.patch("conftest.socket.create_connection"),
        mock.patch("conftest.time.sleep") as sleep,
    ):
        _wait_server(process, tmp_path / "unused.log")
    assert post.call_count == 3
    assert sleep.call_count == 2
    post.assert_called_with(
        "http://127.0.0.1:7000/account/balance",
        json={"login": "__readiness_probe__", "session": 0},
        timeout=(0.2, 0.3),
    )


def test_connection_error_during_startup_is_not_ready():
    with mock.patch(
        "conftest.requests.post", side_effect=requests.ConnectionError("starting")
    ):
        assert not _api_is_ready()


def test_exited_process_reports_server_log(tmp_path):
    process = mock.Mock()
    process.poll.return_value = 1
    log_path = tmp_path / "server.log"
    log_path.write_text("startup failed")
    with mock.patch("conftest.requests.post") as post:
        with pytest.raises(RuntimeError, match="startup failed"):
            _wait_server(process, log_path)
    post.assert_not_called()


def test_missing_routes_have_a_bounded_wait(tmp_path):
    process = mock.Mock()
    process.poll.return_value = None
    log_path = tmp_path / "server.log"
    log_path.write_text("routes are missing")
    with (
        mock.patch("conftest.time.monotonic", side_effect=[0, 0.1, 15.1]),
        mock.patch("conftest.time.sleep"),
        mock.patch(
            "conftest.requests.post", return_value=_http_response(404, "Not Found")
        ),
    ):
        with pytest.raises(RuntimeError, match="API did not become ready"):
            _wait_server(process, log_path)
