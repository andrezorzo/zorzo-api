"""A stand-in for UptimeRobot's v3 API, served on a local port (`serve`), since the pull runs as a subprocess.

It answers `GET /monitors/{id}/stats/uptime` with a `MonitorUptimeStatsDto` that echoes the requested window,
and errors as `ApiErrorResponseDto` (`{code, message}`), both written from UptimeRobot's public OpenAPI
document (`https://cdn.uptimerobot.com/api/openapi.yaml`, read on 2026-12-01). It records every request
(path, query, `Authorization`), so a test can assert what was sent.

`mode` makes it fail: "server_error" (500, `000-013`), "unauthorized" (401, `000-005`), "rate_limited" (429,
`000-014`), "hang", "garbage" (a 200 that isn't JSON), "no_uptime" (a 200 without `uptime`), a 200 whose
`uptime` is wrong ("out_of_range", "negative", "huge", "boolean", "string"), or a 200 whose window is wrong
("bad_dates": not ISO 8601; "reversed": `from` after `to`; "edge": a time UTC can't hold; "sub_second":
`from` and `to` in the same second). "offset" answers well, with the window's times written at +05:00
instead of UTC, and "ancient" answers well with a window in the year 500. Every JSON answer is kept in
`answers`.
"""

import asyncio
from datetime import datetime, timedelta, timezone

import httpx

from tests.fakes.server import FakeServer, start

UPTIME = 99.93  # the figure an "ok" answer reports
# The other fields of an "ok" answer, which the pull ignores.
TOTAL_DOWNTIME_S = 1814
INCIDENT_COUNT = 2
MTBF_S = 1_295_000
HTTP_OK = 200
HANG_S = 60  # far past SNAPSHOT_TIMEOUT
# Failures answered with an error status: (HTTP status, UptimeRobot code).
ERRORS = {
    "server_error": (500, "000-013"),
    "unauthorized": (401, "000-005"),
    "rate_limited": (429, "000-014"),
}
# Wrong figures a 200 can carry; "huge" is past what a float holds, so it can't be checked as one.
BAD_UPTIMES: dict[str, object] = {
    "out_of_range": 100.5,
    "negative": -0.5,
    "huge": 10**400,
    "boolean": True,
    "string": "99.93",
}
BAD_DATE = "last month"
ANSWER_OFFSET = timezone(timedelta(hours=5))  # the "offset" mode's zone
# Modes that answer a fixed window, (from, to), instead of echoing the request's.
FIXED_WINDOWS = {
    "bad_dates": (BAD_DATE, "2026-12-01T00:00:00Z"),
    "edge": ("0001-01-01T00:00:00+05:00", "2026-12-01T00:00:00Z"),  # before 0001-01-01 in UTC
    "sub_second": ("2026-12-01T00:00:00.400Z", "2026-12-01T00:00:00.900Z"),
    "ancient": ("0500-01-01T00:00:00Z", "0500-01-31T00:00:00Z"),
}


class FakeUptimeRobot:
    def __init__(self) -> None:
        self.mode = "ok"
        self.requests: list[httpx.Request] = []
        self.answers: list[dict[str, object]] = []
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
            return httpx.Response(HTTP_OK, text="<html>")
        start_at, end_at = request.url.params.get("from", ""), request.url.params.get("to", "")
        start_at, end_at = FIXED_WINDOWS.get(self.mode, (start_at, end_at))
        if self.mode == "offset":
            start_at, end_at = (
                datetime.fromisoformat(t).astimezone(ANSWER_OFFSET).isoformat() for t in (start_at, end_at)
            )
        if self.mode == "reversed":
            start_at, end_at = end_at, start_at
        stats: dict[str, object] = {
            "uptime": BAD_UPTIMES.get(self.mode, UPTIME),
            "total_downtime_seconds": TOTAL_DOWNTIME_S,
            "incident_count": INCIDENT_COUNT,
            "mtbf": MTBF_S,
            "from": start_at,
            "to": end_at,
        }
        if self.mode == "no_uptime":
            del stats["uptime"]
        self.answers.append(stats)
        return httpx.Response(HTTP_OK, json=stats)

    def serve(self) -> str:
        """Start serving (once) and return the base URL `UPTIMEROBOT_ENDPOINT` takes (`…/v3`). Stopped by
        `stop_all`, which the tests' autouse fixture calls."""
        if self._server is None:
            self._server = FakeServer(self.handle)
            self._base = start(self._server)
        return f"{self._base}/v3"
