"""The snapshot pull (LLD "7. Background processes"): each source's figures into `external_snapshots`.

Each source's puller returns the rows to add, `None` when its key is missing, or raises. The sources run on
their own: a failure of one never stops another.
"""

import math
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import TypeGuard

import httpx
from django.conf import settings
from django.db import transaction

from data.models import ExternalSnapshot, LogEvent

SNAPSHOT_TIMEOUT = 5.0  # seconds, each phase of the HTTP call (LLD "9. Values and configuration")
UPTIME_WINDOW = timedelta(days=30)  # the window of the uptime figure (LLD "9. Values and configuration")
UPTIMEROBOT = "uptimerobot"
UPTIME_KIND = "uptime"
UPTIME_MIN, UPTIME_MAX = 0, 100  # percent
HTTP_OK = 200
ERROR_CODE = re.compile(r"\d{3}-\d{3}")  # UptimeRobot's error codes; anything else is not logged
MONITOR_ID = re.compile(r"[0-9]+")  # UptimeRobot's monitor ids are numbers; nothing else reaches the URL
LANGSMITH = "langsmith"
PROJECT_STATS_KIND = "project_stats"
# The window of the LangSmith project stats: LangSmith keeps traces 14 days on its free plan (LLD "9. Values
# and configuration").
LANGSMITH_STATS_WINDOW = timedelta(days=14)
ERROR_RATE_MIN, ERROR_RATE_MAX = 0, 1  # a share
LATENCY_MIN_S, LATENCY_MAX_S = 0, math.inf  # seconds
RUNS_MIN = 0  # a count of root runs
STATS_KEYS = ("run_count", "latency_p50", "latency_p99", "error_rate")  # LangSmith's names


# The name is the plan's: it is the `error` a failure row records (F02-T03 plan, "Contract").
class InvalidResponse(Exception):  # noqa: N818
    """An answer that isn't good figures; nothing is written, so the last snapshot stays."""

    def __init__(self, response: httpx.Response) -> None:
        super().__init__(f"invalid answer (HTTP {response.status_code})")
        self.response = response


class ProjectNotFound(InvalidResponse):
    """LangSmith knows no project of that name (it creates one at its first trace); nothing is written."""


class ConfigError(Exception):
    """A key without the rest of its source's configuration (UptimeRobot's monitor id, LangSmith's project):
    the pull is wanted, so a half configuration fails instead of skipping."""


@dataclass(frozen=True)
class Row:
    source: str
    kind: str
    payload: dict[str, object]


Puller = Callable[[httpx.Client], list[Row] | None]
ErrorCodeReader = Callable[[httpx.Response], str | None]  # a source's own error code, from a failed answer


def _iso(moment: datetime) -> str:
    """A UTC time as ISO 8601 to the second, in the `Z` form (`isoformat` pads the year to four digits)."""
    assert moment.utcoffset() == timedelta(0), "a UTC time"
    return moment.isoformat(timespec="seconds").replace("+00:00", "Z")


def pull_uptimerobot(client: httpx.Client) -> list[Row] | None:
    """The site monitor's uptime over the last `UPTIME_WINDOW`; `None` without a key."""
    key = settings.UPTIMEROBOT_API_KEY
    if key is None:
        return None
    monitor_id = settings.UPTIMEROBOT_MONITOR_ID
    if monitor_id is None or not MONITOR_ID.fullmatch(monitor_id):
        raise ConfigError("UPTIMEROBOT_MONITOR_ID must be a monitor's number when UPTIMEROBOT_API_KEY is set")
    to = datetime.now(UTC).replace(microsecond=0)
    response = client.get(
        f"{settings.UPTIMEROBOT_ENDPOINT}/monitors/{monitor_id}/stats/uptime",
        params={"from": _iso(to - UPTIME_WINDOW), "to": _iso(to)},
        headers={"Authorization": f"Bearer {key}"},
    )
    body = _answer(response)
    stats = body if isinstance(body, dict) else {}
    uptime, start, end = stats.get("uptime"), stats.get("from"), stats.get("to")
    window = _window(start, end)
    if not _in_range(uptime, UPTIME_MIN, UPTIME_MAX) or window is None:
        raise InvalidResponse(response)
    return [Row(UPTIMEROBOT, UPTIME_KIND, {"uptime_percent": uptime, "from": window[0], "to": window[1]})]


def pull_langsmith(client: httpx.Client) -> list[Row] | None:
    """The project's root runs (one per question) over the last `LANGSMITH_STATS_WINDOW`: their count, median
    and p99 latency and error rate; `None` without a key."""
    key = settings.LANGSMITH_API_KEY
    if key is None:
        return None
    project = settings.LANGSMITH_PROJECT
    if project is None:
        raise ConfigError("LANGSMITH_PROJECT must be set when LANGSMITH_API_KEY is set")
    endpoint, headers = settings.LANGSMITH_ENDPOINT.rstrip("/"), {"x-api-key": key}
    lookup = client.get(f"{endpoint}/sessions", params={"name": project, "limit": 1}, headers=headers)
    found = _answer(lookup)
    if not isinstance(found, list):
        raise InvalidResponse(lookup)
    if not found:
        raise ProjectNotFound(lookup)
    project_id = found[0].get("id") if isinstance(found[0], dict) else None
    if not isinstance(project_id, str) or not project_id:
        raise InvalidResponse(lookup)
    to = datetime.now(UTC).replace(microsecond=0)
    start = to - LANGSMITH_STATS_WINDOW
    response = client.post(
        f"{endpoint}/runs/stats",
        json={"session": [project_id], "is_root": True, "start_time": _iso(start)},
        headers=headers,
    )
    body = _answer(response)
    figures = _project_stats(body if isinstance(body, dict) else {})
    if figures is None:
        raise InvalidResponse(response)
    return [Row(LANGSMITH, PROJECT_STATS_KIND, {**figures, "from": _iso(start), "to": _iso(to)})]


def _project_stats(stats: dict[str, object]) -> dict[str, object] | None:
    """The four figures, or `None` unless the count is a non-negative integer, each latency a non-negative
    number of seconds and the error rate a share. Each latency and the error rate may be null with any count:
    LangSmith is expected to answer null when the window has no root runs, or only pending ones (to confirm
    at the first production traces). A missing key is invalid."""
    if not all(name in stats for name in STATS_KEYS):
        return None
    runs, p50, p99, error_rate = (stats[name] for name in STATS_KEYS)
    if not valid_run_count(runs):
        return None
    latencies_ok = all(_null_or_in_range(value, LATENCY_MIN_S, LATENCY_MAX_S) for value in (p50, p99))
    if not latencies_ok or not _null_or_in_range(error_rate, ERROR_RATE_MIN, ERROR_RATE_MAX):
        return None
    return {"runs": runs, "latency_p50_s": p50, "latency_p99_s": p99, "error_rate": error_rate}


def valid_run_count(runs: object) -> TypeGuard[int]:
    """A count of root runs: an integer (not a bool) of at least `RUNS_MIN`. `/dash/evals` reads the stored
    count by the same rule."""
    return isinstance(runs, int) and not isinstance(runs, bool) and runs >= RUNS_MIN


def _null_or_in_range(value: object, low: float, high: float) -> bool:
    return value is None or _in_range(value, low, high)


def _in_range(value: object, low: float, high: float) -> bool:
    """A finite number from `low` to `high`. `bool` is an `int`, but a true/false figure is not a number, and
    nor is an integer past what a float holds."""
    if not isinstance(value, int | float) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value) and low <= value <= high
    except OverflowError:
        return False


def _window(start: object, end: object) -> tuple[str, str] | None:
    """The window as UTC `Z` times to the second, or `None` unless both are ISO 8601 (the `Z` form too), both
    fit in UTC and `from` comes before `to` once cut to the second, so the stored strings keep that order. A
    time without an offset is UTC."""
    if not isinstance(start, str) or not isinstance(end, str):
        return None
    try:
        start_at, end_at = (_utc(datetime.fromisoformat(value)) for value in (start, end))
    except (ValueError, OverflowError):  # not ISO 8601, or past the calendar's edge once in UTC
        return None
    return (_iso(start_at), _iso(end_at)) if start_at < end_at else None


def _utc(moment: datetime) -> datetime:
    """In UTC, cut to the second."""
    aware = moment.astimezone(UTC) if moment.tzinfo is not None else moment.replace(tzinfo=UTC)
    return aware.replace(microsecond=0)


def _answer(response: httpx.Response) -> object:
    """A good answer's JSON body (`None` when it isn't JSON); an error status raises `HTTPStatusError`, and
    any other status but 200 `InvalidResponse`."""
    response.raise_for_status()
    if response.status_code != HTTP_OK:
        raise InvalidResponse(response)
    return _json(response)


def _json(response: httpx.Response) -> object:
    try:
        return response.json()
    except ValueError:  # not JSON, or not UTF-8
        return None


def _uptimerobot_error_code(response: httpx.Response) -> str | None:
    body = _json(response)
    code = body.get("code") if isinstance(body, dict) else None
    return code if isinstance(code, str) and ERROR_CODE.fullmatch(code) else None


@dataclass(frozen=True)
class Source:
    name: str
    pull: Puller
    error_code: ErrorCodeReader | None = None  # None: the source has no error code to log


SOURCES = (
    Source(UPTIMEROBOT, pull_uptimerobot, _uptimerobot_error_code),
    Source(LANGSMITH, pull_langsmith),  # LangSmith has no error code like UptimeRobot's
)


@dataclass(frozen=True)
class PullResult:
    source: str
    added: int
    skipped: bool
    error: Exception | None = None
    error_code: ErrorCodeReader | None = field(default=None, compare=False)  # the source's


def run() -> list[PullResult]:
    """Run every source with one HTTP client; each writes its own rows."""
    # No redirects (httpx's default) and no retries: the next run is the retry.
    with httpx.Client(timeout=httpx.Timeout(SNAPSHOT_TIMEOUT), follow_redirects=False) as client:
        return [_pull_one(source, client) for source in SOURCES]


def _pull_one(source: Source, client: httpx.Client) -> PullResult:
    try:
        rows = source.pull(client)
        if rows is None:
            return PullResult(source.name, 0, skipped=True)
        with transaction.atomic():  # a failure mid-source leaves none of its rows
            for row in rows:
                ExternalSnapshot.objects.create(source=row.source, kind=row.kind, payload=row.payload)
    except Exception as exc:  # any failure of one source; the others still run
        return PullResult(source.name, 0, skipped=False, error=exc, error_code=source.error_code)
    return PullResult(source.name, len(rows), skipped=False)


def record_failures(results: Iterable[PullResult]) -> None:
    """One `snapshot_failed` row per failed source: the error's class, the HTTP status and the source's own
    error code (null for a source without one, like LangSmith), never a message, a body or a URL, which could
    quote the request (LLD "7. Background processes")."""
    for result in results:
        if result.error is None:
            continue
        error = result.error
        status, code = None, None
        if isinstance(error, httpx.HTTPStatusError | InvalidResponse):
            status = error.response.status_code
            code = result.error_code(error.response) if result.error_code is not None else None
        LogEvent.objects.create(
            level="warning",
            source="app",
            component="snapshot",
            event="snapshot_failed",
            fields={
                "source": result.source,
                "error": type(error).__name__,
                "status": status,
                "code": code,
            },
        )
