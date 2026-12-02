"""The status and active chain panels of `/dash/` (F02-T07; LLD "Dashboard pages", "Status").

The mode and the cooldowns are the gateway state the API wrote (`gateway_states`), shown as written: the page
never recomputes the rule (spec, "Status"). A missing row, one past its `fresh_until` (compared with the
database's clock) or one whose cooldowns can't be read shows as unknown. The uptime is the latest UptimeRobot
snapshot; the active chain is the dashboard's models file, shown only when its hash is the one the API wrote.
"""

import logging
import math
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal

from data.models import GATEWAY_MODES, GATEWAY_REASONS, ExternalSnapshot, GatewayState
from django.conf import settings
from django.db.models import BooleanField, ExpressionWrapper, Q
from django.db.models.functions import Now
from rag_dashboard.models_file import ModelsFileError, StageChain, read_chains

log = logging.getLogger(__name__)

UPTIMEROBOT, UPTIME_KIND = "uptimerobot", "uptime"
DAY_S = 86400
COOLDOWN_FIELDS = ("stage", "provider", "model", "status", "started_at", "until")

Unknown = Literal["missing", "stale", "unreadable"]


@dataclass(frozen=True)
class Cooling:
    stage: str
    provider: str
    model: str
    status: str
    started_at: datetime
    until: datetime


@dataclass(frozen=True)
class State:
    mode: str
    reason: str | None
    taken_at: datetime
    cooldowns: list[Cooling]


@dataclass(frozen=True)
class Uptime:
    percent: float
    days: int
    taken_at: datetime


@dataclass(frozen=True)
class Status:
    state: State | None
    unknown: Unknown | None  # why the state is None
    last_taken_at: datetime | None  # a stale state's time
    uptime: Uptime | None
    stages: list[StageChain]  # the dashboard's models file; empty when it can't be read
    chain: Literal["shown", "unknown", "unavailable"]  # shown: the file is the one the API wrote it ran


def status() -> Status:
    row = GatewayState.objects.annotate(
        fresh=ExpressionWrapper(Q(fresh_until__gt=Now()), output_field=BooleanField())
    ).first()
    state: State | None = None
    unknown: Unknown | None = None
    last_taken_at = None
    if row is None:
        unknown = "missing"
    elif not row.fresh:
        unknown, last_taken_at = "stale", row.taken_at
    else:
        state = _state(row)
        unknown = None if state is not None else "unreadable"
    stages, chain = _chain(row)
    return Status(state, unknown, last_taken_at, _uptime(), stages, chain)


def _state(row: GatewayState) -> State | None:
    """The row's state, or None when what it holds can't be read."""
    if row.mode not in GATEWAY_MODES or (row.reason is not None and row.reason not in GATEWAY_REASONS):
        return None
    cooldowns = row.cooldowns
    if not isinstance(cooldowns, list):
        return None
    read = [_cooling(item) for item in cooldowns]
    if any(c is None for c in read):
        return None
    return State(row.mode, row.reason, row.taken_at, [c for c in read if c is not None])


def _cooling(item: Any) -> Cooling | None:
    if not isinstance(item, dict) or not all(isinstance(item.get(f), str) for f in COOLDOWN_FIELDS):
        return None
    try:
        started_at, until = datetime.fromisoformat(item["started_at"]), datetime.fromisoformat(item["until"])
    except ValueError:
        return None
    if started_at.tzinfo is None or until.tzinfo is None:
        return None
    return Cooling(item["stage"], item["provider"], item["model"], item["status"], started_at, until)


def _uptime() -> Uptime | None:
    """The latest UptimeRobot uptime, with its window in whole days; None without one (or one unreadable)."""
    snapshot = (
        ExternalSnapshot.objects.filter(source=UPTIMEROBOT, kind=UPTIME_KIND)
        .order_by("-taken_at", "-id")
        .first()
    )
    if snapshot is None or not isinstance(snapshot.payload, dict):
        return None
    payload = snapshot.payload
    percent, start, end = payload.get("uptime_percent"), payload.get("from"), payload.get("to")
    if isinstance(percent, bool) or not isinstance(percent, int | float) or not math.isfinite(percent):
        return None
    try:
        window = datetime.fromisoformat(str(end)) - datetime.fromisoformat(str(start))
    except (TypeError, ValueError):
        return None
    return Uptime(float(percent), round(window.total_seconds() / DAY_S), snapshot.taken_at)


def _chain(row: GatewayState | None) -> tuple[list[StageChain], Literal["shown", "unknown", "unavailable"]]:
    """The dashboard's models file, shown when it is the one the last API process ran (fresh row or stale):
    a mismatch is never shown as the truth."""
    try:
        chains = read_chains(settings.MODELS_FILE)
    except ModelsFileError as exc:
        log.error("models_file_unreadable: %s", exc)
        return [], "unavailable"
    if row is None or row.models_sha256 != chains.sha256:
        return chains.stages, "unknown"
    return chains.stages, "shown"
