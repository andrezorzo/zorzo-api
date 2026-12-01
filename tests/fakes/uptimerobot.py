"""A stand-in for UptimeRobot's v3 API, served on a local port (`serve`), since the pull runs as a subprocess.

It answers `GET /monitors/{id}/stats/uptime` with a `MonitorUptimeStatsDto` that echoes the requested window,
and errors as `ApiErrorResponseDto` (`{code, message}`), both written from UptimeRobot's public OpenAPI
document (`https://cdn.uptimerobot.com/api/openapi.yaml`, read on 2026-12-01). It records every request
(path, query, `Authorization`), so a test can assert what was sent.

`mode` makes it fail: "server_error" (500, `000-013`), "unauthorized" (401, `000-005`), "rate_limited" (429,
`000-014`), "hang", "garbage" (a 200 that isn't JSON), "no_uptime" (a 200 without `uptime`) or
"out_of_range" (a 200 whose `uptime` is above 100).
"""

import asyncio

import httpx

from tests.fakes.openrouter import _RUNNING
from tests.fakes.server import FakeServer

UPTIME = 99.93  # the figure an "ok" answer reports
OUT_OF_RANGE_UPTIME = 100.5
HANG_S = 60  # far past SNAPSHOT_TIMEOUT
# Failures answered with an error status: (HTTP status, UptimeRobot code).
ERRORS = {
    "server_error": (500, "000-013"),
    "unauthorized": (401, "000-005"),
    "rate_limited": (429, "000-014"),
}


class FakeUptimeRobot:
    def __init__(self) -> None:
        self.mode = "ok"
        self.requests: list[httpx.Request] = []
        self._server: FakeServer | None = None
        self._base = ""

    async def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.mode in ERRORS:
            status, code = ERRORS[self.mode]
            return httpx.Response(status, json={"code": code, "message": "fake failure"})
        if self.mode == "hang":
            await asyncio.sleep(HANG_S)
        if self.mode == "garbage":
            return httpx.Response(200, text="<html>")
        stats: dict[str, object] = {
            "uptime": OUT_OF_RANGE_UPTIME if self.mode == "out_of_range" else UPTIME,
            "total_downtime_seconds": 1814,
            "incident_count": 2,
            "mtbf": 1_295_000,
            "from": request.url.params.get("from", ""),
            "to": request.url.params.get("to", ""),
        }
        if self.mode == "no_uptime":
            del stats["uptime"]
        return httpx.Response(200, json=stats)

    def serve(self) -> str:
        """Start serving (once) and return the base URL `UPTIMEROBOT_ENDPOINT` takes (`…/v3`). Stopped by
        `stop_all`, which the tests' autouse fixture calls."""
        if self._server is None:
            self._server = FakeServer(self.handle)
            self._base = self._server.__enter__()
            _RUNNING.append(self._server)
        return f"{self._base}/v3"
