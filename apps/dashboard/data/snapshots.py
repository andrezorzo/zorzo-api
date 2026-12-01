"""The snapshot pull (LLD "7. Background processes"): each source's figures into `external_snapshots`.

Each source is a function that returns the rows to add, `None` when its key is missing, or raises. The sources
run on their own: a failure of one never stops another. F03 adds the LangSmith source to `SOURCES`.
"""

import math
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import httpx
from django.conf import settings

from data.models import ExternalSnapshot, LogEvent

SNAPSHOT_TIMEOUT = 5.0  # seconds, each phase of the HTTP call (LLD "9. Values and configuration")
UPTIME_WINDOW = timedelta(days=30)  # the window of the uptime figure (LLD "9. Values and configuration")
UPTIMEROBOT = "uptimerobot"
UPTIME_KIND = "uptime"
UPTIME_MIN, UPTIME_MAX = 0, 100  # percent
OK = 200
ERROR_CODE = re.compile(r"\d{3}-\d{3}")  # UptimeRobot's error codes; anything else is not logged


# The name is the plan's: it is the `error` a failure row records (F02-T03 plan, "Contract").
class InvalidResponse(Exception):  # noqa: N818
    """An answer that isn't a good uptime figure; nothing is written, so the last snapshot stays."""

    def __init__(self, response: httpx.Response) -> None:
        super().__init__(f"invalid answer (HTTP {response.status_code})")
        self.response = response


class ConfigError(Exception):
    """A key without its monitor id: the pull is wanted, so a half configuration fails instead of skipping."""


@dataclass(frozen=True)
class Row:
    source: str
    kind: str
    payload: dict[str, object]


Puller = Callable[[httpx.Client], list[Row] | None]


def _iso(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def pull_uptimerobot(client: httpx.Client) -> list[Row] | None:
    """The site monitor's uptime over the last `UPTIME_WINDOW`; `None` without a key."""
    key = settings.UPTIMEROBOT_API_KEY
    if key is None:
        return None
    if settings.UPTIMEROBOT_MONITOR_ID is None:
        raise ConfigError("UPTIMEROBOT_MONITOR_ID is required with UPTIMEROBOT_API_KEY")
    to = datetime.now(UTC).replace(microsecond=0)
    response = client.get(
        f"{settings.UPTIMEROBOT_ENDPOINT}/monitors/{settings.UPTIMEROBOT_MONITOR_ID}/stats/uptime",
        params={"from": _iso(to - UPTIME_WINDOW), "to": _iso(to)},
        headers={"Authorization": f"Bearer {key}"},
    )
    response.raise_for_status()
    body = _json(response)
    if response.status_code != OK or not isinstance(body, dict):
        raise InvalidResponse(response)
    uptime, start, end = body.get("uptime"), body.get("from"), body.get("to")
    # `bool` is an `int`; a true/false figure is not an uptime.
    if isinstance(uptime, bool) or not isinstance(uptime, int | float) or not math.isfinite(uptime):
        raise InvalidResponse(response)
    if not UPTIME_MIN <= uptime <= UPTIME_MAX or not isinstance(start, str) or not isinstance(end, str):
        raise InvalidResponse(response)
    return [Row(UPTIMEROBOT, UPTIME_KIND, {"uptime_percent": uptime, "from": start, "to": end})]


def _json(response: httpx.Response) -> object:
    try:
        return response.json()
    except ValueError:  # not JSON, or not UTF-8
        return None


SOURCES: tuple[tuple[str, Puller], ...] = ((UPTIMEROBOT, pull_uptimerobot),)


@dataclass(frozen=True)
class PullResult:
    source: str
    added: int
    skipped: bool
    error: Exception | None = None


def run() -> list[PullResult]:
    """Run every source with one HTTP client; each writes its own rows."""
    results = []
    # No redirects (httpx's default) and no retries: the next run is the retry.
    with httpx.Client(timeout=httpx.Timeout(SNAPSHOT_TIMEOUT), follow_redirects=False) as client:
        for name, pull in SOURCES:
            try:
                rows = pull(client)
                if rows is None:
                    results.append(PullResult(name, 0, skipped=True))
                    continue
                for row in rows:
                    ExternalSnapshot.objects.create(source=row.source, kind=row.kind, payload=row.payload)
            except Exception as exc:  # any failure of one source; the others still run
                results.append(PullResult(name, 0, skipped=False, error=exc))
                continue
            results.append(PullResult(name, len(rows), skipped=False))
    return results


def record_failures(results: Iterable[PullResult]) -> None:
    """One `snapshot_failed` row per failed source: the error's class, the HTTP status and UptimeRobot's
    code, never a message, a body or a URL, which could quote the request (LLD "7. Background processes")."""
    for result in results:
        if result.error is None:
            continue
        error = result.error
        response = error.response if isinstance(error, httpx.HTTPStatusError | InvalidResponse) else None
        LogEvent.objects.create(
            level="warning",
            source="app",
            component="snapshot",
            event="snapshot_failed",
            fields={
                "source": result.source,
                "error": type(error).__name__,
                "status": response.status_code if response is not None else None,
                "code": _error_code(response) if response is not None else None,
            },
        )


def _error_code(response: httpx.Response) -> str | None:
    body = _json(response)
    code = body.get("code") if isinstance(body, dict) else None
    return code if isinstance(code, str) and ERROR_CODE.fullmatch(code) else None
