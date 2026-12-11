"""The newest external snapshot of a source and kind, and its window, as `/dash/` (uptime) and `/dash/evals`
(LangSmith) read them (LLD "Dashboard pages")."""

from datetime import datetime, timedelta
from typing import Any

from data.models import ExternalSnapshot

DAY = timedelta(days=1)


def latest_snapshot(source: str, kind: str) -> ExternalSnapshot | None:
    """The newest row of `source` and `kind` (ties by id), or None without one."""
    return ExternalSnapshot.objects.filter(source=source, kind=kind).order_by("-taken_at", "-id").first()


def window_days(payload: dict[str, Any]) -> int | None:
    """The payload's window, `from` to `to`, in whole days, or None unless both are ISO 8601 times that can be
    subtracted (both with an offset, or both without)."""
    try:
        window = datetime.fromisoformat(str(payload.get("to"))) - datetime.fromisoformat(
            str(payload.get("from"))
        )
    except (TypeError, ValueError):
        return None
    return round(window / DAY)
