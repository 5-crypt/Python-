"""Small requests-based HTTP client with shared Session and diagnostics."""

from dataclasses import dataclass
import json
import logging
import time
from typing import Any, Dict, Optional

import requests

logger = logging.getLogger(__name__)


class RequestError(RuntimeError):
    """Raised when a request cannot be sent or a response cannot be decoded."""


@dataclass
class ApiResponse:
    status_code: int
    elapsed_ms: float
    headers: Dict[str, str]
    body: Any
    raw: requests.Response

    def json(self) -> Any:
        return self.body

    def assert_status(self, expected: int) -> "ApiResponse":
        if self.status_code != expected:
            raise AssertionError(
                f"Expected HTTP {expected}, got {self.status_code}; body={self.body!r}"
            )
        return self

    def assert_json_fields(self, **expected: Any) -> "ApiResponse":
        if not isinstance(self.body, dict):
            raise AssertionError(f"Expected JSON object, got {type(self.body).__name__}")
        missing_or_wrong = {
            key: (expected_value, self.body.get(key))
            for key, expected_value in expected.items()
            if self.body.get(key) != expected_value
        }
        if missing_or_wrong:
            raise AssertionError(f"JSON fields mismatch: {missing_or_wrong}")
        return self


class ApiClient:
    """HTTP client intended to be shared by a test session."""

    def __init__(
        self,
        base_url: str,
        timeout: float = 5.0,
        session: Optional[requests.Session] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = session or requests.Session()

    def request(self, method: str, path: str, **kwargs: Any) -> ApiResponse:
        url = path if path.startswith("http://") or path.startswith("https://") else f"{self.base_url}/{path.lstrip('/')}"
        kwargs.setdefault("timeout", self.timeout)
        started = time.perf_counter()
        try:
            response = self.session.request(method.upper(), url, **kwargs)
        except requests.RequestException as exc:
            logger.exception("request failed method=%s url=%s", method.upper(), url)
            raise RequestError(f"Request failed: {method.upper()} {url}: {exc}") from exc
        elapsed_ms = (time.perf_counter() - started) * 1000
        body = self._decode_body(response)
        logger.info(
            "request method=%s url=%s status=%s elapsed_ms=%.2f",
            method.upper(), url, response.status_code, elapsed_ms,
        )
        if response.status_code >= 400:
            logger.error(
                "request failed method=%s url=%s status=%s body=%r",
                method.upper(), url, response.status_code, body,
            )
        return ApiResponse(response.status_code, elapsed_ms, dict(response.headers), body, response)

    def get(self, path: str, **kwargs: Any) -> ApiResponse:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs: Any) -> ApiResponse:
        return self.request("POST", path, **kwargs)

    def put(self, path: str, **kwargs: Any) -> ApiResponse:
        return self.request("PUT", path, **kwargs)

    def delete(self, path: str, **kwargs: Any) -> ApiResponse:
        return self.request("DELETE", path, **kwargs)

    @staticmethod
    def _decode_body(response: requests.Response) -> Any:
        if not response.content:
            return None
        content_type = response.headers.get("Content-Type", "")
        if "json" in content_type.lower():
            try:
                return response.json()
            except (ValueError, json.JSONDecodeError) as exc:
                raise RequestError("Response declared JSON but could not be decoded") from exc
        return response.text

