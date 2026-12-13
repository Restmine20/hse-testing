from unittest import mock

import pytest
import requests

from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.ApiClient import ApiClient


@pytest.mark.parametrize(
    "method,args,path,payload",
    [
        (
            "register",
            ("user", "secret"),
            "/register",
            {"login": "user", "password": "secret"},
        ),
        (
            "login",
            ("user", "secret"),
            "/login",
            {"login": "user", "password": "secret"},
        ),
        ("logout", ("user", 7), "/account/logout", {"login": "user", "session": 7}),
        (
            "get_balance",
            ("user", 7),
            "/account/balance",
            {"login": "user", "session": 7},
        ),
        (
            "deposit",
            ("user", 7, 5.0),
            "/account/deposit",
            {"login": "user", "session": 7, "amount": 5.0},
        ),
        (
            "withdraw",
            ("user", 7, 5.0),
            "/account/withdraw",
            {"login": "user", "session": 7, "amount": 5.0},
        ),
    ],
)
def test_http_requests_keep_tls_validation_and_use_timeouts(
    method, args, path, payload
):
    with mock.patch("ru.hse.client.ApiClient.requests.post") as post:
        response = post.return_value.__enter__.return_value
        response.text = "0"
        result = getattr(ApiClient("https://example.test/"), method)(*args)
        assert result.code == OperationResponse.SUCCEED
        post.assert_called_once_with(
            f"https://example.test{path}", json=payload, timeout=(3.05, 10.0)
        )
        response.raise_for_status.assert_called_once_with()


@pytest.mark.parametrize(
    "error,code",
    [
        (requests.ConnectionError("offline"), OperationResponse.CONNECTION_ERROR),
        (requests.Timeout("timeout"), OperationResponse.UNDEFINED_ERROR),
        (requests.HTTPError("HTTP failure"), OperationResponse.UNDEFINED_ERROR),
    ],
)
def test_http_failures_are_reported(error, code):
    with mock.patch("ru.hse.client.ApiClient.requests.post", side_effect=error):
        assert ApiClient("https://example.test").get_balance("user", 7).code == code


@pytest.mark.parametrize("url", ["file:///tmp/server", "localhost:7000", "https://"])
def test_invalid_urls_are_rejected(url):
    with pytest.raises(ValueError):
        ApiClient(url)


def test_ping_retries_without_a_shell():
    client = ApiClient("http://localhost:7000")
    with mock.patch(
        "ru.hse.client.ApiClient.socket.create_connection",
        side_effect=[OSError("offline"), mock.MagicMock()],
    ) as connect:
        assert client.ping("localhost", 2)
        assert connect.call_count == 2
        connect.assert_called_with(("localhost", 7000), timeout=3.05)


def test_ping_with_no_retries_does_not_connect():
    client = ApiClient("http://localhost:7000")
    with mock.patch("ru.hse.client.ApiClient.socket.create_connection") as connect:
        assert not client.ping("localhost", 0)
        connect.assert_not_called()
