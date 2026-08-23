"""Shared fixtures plus an in-process REST service for deterministic tests."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Any, Dict

import pytest

from api_framework.client import ApiClient
from api_framework.config import settings
from api_framework.logging_config import configure_logging


class UserHandler(BaseHTTPRequestHandler):
    users: Dict[int, Dict[str, Any]] = {1: {"id": 1, "name": "Ada"}}

    def _send(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path.startswith("/users/"):
            try:
                user_id = int(self.path.rsplit("/", 1)[1])
            except ValueError:
                self._send(400, {"error": "invalid id"})
                return
            user = self.users.get(user_id)
            self._send(200, user) if user else self._send(404, {"error": "not found"})
            return
        self._send(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/users":
            self._send(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self._send(400, {"error": "invalid json"})
            return
        if not payload.get("name"):
            self._send(422, {"error": "name is required"})
            return
        new_id = max(self.users) + 1
        self.users[new_id] = {"id": new_id, "name": payload["name"]}
        self._send(201, self.users[new_id])

    def log_message(self, *_: Any) -> None:
        return


@pytest.fixture(scope="session", autouse=True)
def logging_setup() -> None:
    configure_logging(settings.log_level)


@pytest.fixture(scope="session")
def api_server() -> str:
    server = ThreadingHTTPServer(("127.0.0.1", 0), UserHandler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join(timeout=2)


@pytest.fixture
def client(api_server: str) -> ApiClient:
    return ApiClient(api_server, timeout=settings.timeout)

