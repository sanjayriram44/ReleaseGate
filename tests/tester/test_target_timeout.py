"""The tester waits long enough for a target that is slow to wake up (Phase 5 autograder Q4).

Team 2's Cloud Run system took 15.8 s and 16.2 s to answer its first request after idling
(2026-12-10 and 2026-12-11), past the old 15 s per-call timeout, so tester setup against it
failed with a communication error and Q4 scored 0/8. These tests use a real local HTTP server
whose setup answers slowly."""

import json
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

import tester.main
from tester.main import create_app, default_client

SLOW_S = 1.0


class _SlowSystem(BaseHTTPRequestHandler):
    def _send(self, status: int, body: dict[str, str]) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:  # noqa: N802 - http.server's name
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        time.sleep(SLOW_S)  # a cold start
        self._send(201, {"session_id": body["session_id"]})

    def do_GET(self) -> None:  # noqa: N802
        self._send(404, {"message": "no such route", "source": "system"})

    def log_message(self, *args: object) -> None:
        pass


@pytest.fixture
def slow_url() -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _SlowSystem)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


def _tester() -> TestClient:
    return TestClient(create_app("fixtures", host_check=lambda _: None))


def test_the_default_timeout_outlasts_a_cloud_run_cold_start() -> None:
    assert tester.main.TIMEOUT_S >= 60  # 4x the slowest cold start seen (16.2 s)
    assert default_client("http://x").timeout.read == tester.main.TIMEOUT_S


def test_setup_waits_for_a_slow_system(slow_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tester.main, "TIMEOUT_S", SLOW_S * 3)
    r = _tester().post("/test/setup", json={"target_url": slow_url})
    assert r.status_code == 201 and r.json()["session_id"]


def test_setup_still_reports_a_system_that_never_answers(
    slow_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tester.main, "TIMEOUT_S", SLOW_S / 4)
    r = _tester().post("/test/setup", json={"target_url": slow_url})
    assert r.status_code == 500 and r.json()["source"] == "communication"
