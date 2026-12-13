import os
import shutil
import socket
import subprocess
import time
from pathlib import Path

import pytest
import requests

from ru.hse.OperationResponse import OperationResponse


def _port_is_open():
    try:
        with socket.create_connection(("127.0.0.1", 7000), timeout=0.2):
            return True
    except OSError:
        return False


def _api_is_ready():
    # This route is registered last, after the Java server has opened its port.
    # An unknown account checks routing without creating accounts or sessions.
    try:
        with requests.post(
            "http://127.0.0.1:7000/account/balance",
            json={"login": "__readiness_probe__", "session": 0},
            timeout=(0.2, 0.3),
        ) as response:
            if response.status_code != 200:
                return False
            result = OperationResponse.from_string(response.text)
            return result.code == OperationResponse.NOT_LOGGED
    except requests.RequestException:
        return False


def _wait_server(process, log_path, timeout=15):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Java server exited:\n{log_path.read_text()}")
        if _api_is_ready():
            return
        time.sleep(0.1)
    raise RuntimeError(f"Java server API did not become ready:\n{log_path.read_text()}")


@pytest.fixture(scope="session")
def server_url(tmp_path_factory):
    external_url = os.getenv("SERVER_URL")
    if external_url:
        yield external_url
        return
    java = shutil.which("java")
    if java is None:
        raise RuntimeError("Java 17+ is required for system tests")
    if _port_is_open():
        raise RuntimeError("Port 7000 is occupied; stop the other server first")
    server_dir = Path(__file__).resolve().parents[1] / "server"
    work_dir = tmp_path_factory.mktemp("java-server")
    log_path = work_dir / "server.log"
    with log_path.open("w") as log:
        with subprocess.Popen(
            [java, "-jar", str(server_dir / "HomeTask04Java.jar")],
            cwd=work_dir,
            stdout=log,
            stderr=subprocess.STDOUT,
        ) as process:
            try:
                _wait_server(process, log_path)
                yield "http://127.0.0.1:7000"
            finally:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
