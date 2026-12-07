"""A stand-in for LangSmith's API, served on a local port: the ingest endpoint the SDK posts to, which records
what it receives or hangs, and the two calls of the dashboard's snapshot pull (LLD "10. Development
environment").

The SDK posts run operations as `multipart/form-data` to `/runs/multipart`, each part named
`<post|patch>.<run id>[.<field>]`; `runs()` folds them into one dict per run, in the order the runs were
first posted.

The pull's calls: `GET /sessions?name=…&limit=1` answers `projects` (one project by default, `[]` for a
project that isn't found), and `POST /runs/stats` answers `stats`, the keys LangSmith's reply was seen to
carry (F03-T06 `langsmith-reply.md`), which a test can change or delete. `mode` makes them fail:
"server_error" (500 on the stats), "sessions_error" (500 on the project lookup), "garbage" (a 200 that isn't
JSON on the stats), or "hang" (every request waits). Every request is kept in `requests`.
"""

import asyncio
import email
import json
from dataclasses import dataclass
from email.message import Message
from typing import Any, cast

import httpx

from tests.fakes.server import FakeServer, start

HANG_S = 60
HTTP_OK = 200
HTTP_ACCEPTED = 202
HTTP_SERVER_ERROR = 500
PROJECT_ID = "5f0c8a52-3b8e-4d61-9c4e-2a7d1e9b6f30"  # a project's id: a UUID
PROJECT_NAME = "test-project"
# The figures of an "ok" stats reply: root runs, latencies in seconds, error rate as a share.
RUNS = 37
LATENCY_P50_S = 2.345
LATENCY_P99_S = 9.876
ERROR_RATE = 0.054
# The reply's other keys, which the pull ignores.
OTHER_STATS: dict[str, object] = {
    "first_token_p50": None,
    "first_token_p99": None,
    "total_tokens": 51_234,
    "prompt_tokens": 40_100,
    "completion_tokens": 11_134,
    "total_cost": 0.0,
    "streaming_rate": 0.0,
    "run_facets": [],
    "feedback_stats": {},
}
# The error body: its `code` looks like UptimeRobot's, so a test sees the pull never logs it for LangSmith.
ERROR_BODY = {"detail": "fake failure", "code": "000-013"}


@dataclass(frozen=True)
class Received:
    path: str
    body: bytes
    content_type: str


class FakeLangSmith:
    def __init__(self) -> None:
        self.mode = "ok"  # "hang": every request waits, as an unreachable endpoint does
        self.requests: list[httpx.Request] = []
        self.projects: list[dict[str, object]] = [{"id": PROJECT_ID, "name": PROJECT_NAME}]
        self.stats: dict[str, object] = {
            "run_count": RUNS,
            "latency_p50": LATENCY_P50_S,
            "latency_p99": LATENCY_P99_S,
            "error_rate": ERROR_RATE,
            **OTHER_STATS,
        }
        self._server: FakeServer | None = None

    async def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.mode == "hang":
            await asyncio.sleep(HANG_S)
        if request.method == "GET" and request.url.path == "/sessions":
            if self.mode == "sessions_error":
                return httpx.Response(HTTP_SERVER_ERROR, json=ERROR_BODY)
            return httpx.Response(HTTP_OK, json=self.projects)
        if request.method == "POST" and request.url.path == "/runs/stats":
            if self.mode == "server_error":
                return httpx.Response(HTTP_SERVER_ERROR, json=ERROR_BODY)
            if self.mode == "garbage":
                return httpx.Response(HTTP_OK, text="<html>")
            return httpx.Response(HTTP_OK, json=self.stats)
        return httpx.Response(HTTP_ACCEPTED, json={})

    @property
    def received(self) -> list[Received]:
        """Every request, as the ingest tests read them."""
        return [Received(r.url.path, r.content, r.headers.get("content-type", "")) for r in self.requests]

    def serve(self) -> str:
        """Start serving (once); the URL to give the SDK as its endpoint. `stop_all` stops it."""
        if self._server is None:
            self._server = FakeServer(self.handle)
            self.url = start(self._server)
        return self.url

    def text(self) -> str:
        """Everything received, as text, for a test that looks for what must not be there."""
        return "\n".join(r.body.decode("utf-8", errors="replace") for r in self.received)

    def runs(self) -> list[dict[str, Any]]:
        """One dict per run, its posted and patched fields merged."""
        runs: dict[str, dict[str, Any]] = {}
        for received in self.received:
            for name, value in _parts(received):
                _, run_id, *field = name.split(".", 2)
                run = runs.setdefault(run_id, {})
                if field:
                    run[field[0]] = value
                elif isinstance(value, dict):
                    run.update(value)
        return list(runs.values())


def _parts(received: Received) -> list[tuple[str, Any]]:
    message = email.message_from_bytes(
        b"Content-Type: " + received.content_type.encode() + b"\r\n\r\n" + received.body
    )
    found = []
    parts = cast(list[Message], message.get_payload()) if message.is_multipart() else []
    for part in parts:
        name = part.get_param("name", header="content-disposition")
        payload = part.get_payload(decode=True)
        if isinstance(name, str) and isinstance(payload, bytes) and name.split(".")[0] in ("post", "patch"):
            try:
                found.append((name, json.loads(payload)))
            except ValueError:
                continue  # an attachment, not a run field
    return found
