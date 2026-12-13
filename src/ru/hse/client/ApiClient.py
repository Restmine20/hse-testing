import socket
from urllib.parse import urlparse

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse


class ApiClient(IAccountDataSource, IAuthorizationSource):
    def __init__(self, url: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError("An absolute HTTP or HTTPS server URL is required")
        self.connection_uri = url.rstrip("/")

    def _post(
        self, path: str, payload: dict[str, str | int | float]
    ) -> OperationResponse:
        try:
            with requests.post(
                f"{self.connection_uri}{path}",
                json=payload,
                timeout=(3.05, 10.0),
            ) as response:
                response.raise_for_status()
                return OperationResponse.from_string(response.text)
        except requests.ConnectionError as error:
            return OperationResponse(OperationResponse.CONNECTION_ERROR, str(error))
        except requests.RequestException as error:
            return OperationResponse(OperationResponse.UNDEFINED_ERROR, str(error))

    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/withdraw", {"login": login, "session": session, "amount": balance}
        )

    def deposit(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/deposit", {"login": login, "session": session, "amount": balance}
        )

    def get_balance(self, login: str, session: int) -> OperationResponse:
        return self._post("/account/balance", {"login": login, "session": session})

    def register(self, login: str, password: str) -> OperationResponse:
        return self._post("/register", {"login": login, "password": password})

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post("/login", {"login": login, "password": password})

    def logout(self, login: str, active_session: int) -> OperationResponse:
        return self._post(
            "/account/logout", {"login": login, "session": active_session}
        )

    @staticmethod
    def _can_connect(host: str, port: int) -> bool:
        try:
            with socket.create_connection((host, port), timeout=3.05):
                return True
        except OSError:
            return False

    def ping(self, host: str, retry_count: int) -> bool:
        # Probe the configured server port directly, without invoking a shell.
        parsed = urlparse(self.connection_uri)
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        return any(self._can_connect(host, port) for _ in range(max(0, retry_count)))
