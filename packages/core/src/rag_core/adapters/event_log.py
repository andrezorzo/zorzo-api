"""`log_events` rows for events that belong to no request (LLD "Logs"), written in the background."""

import json
from typing import Any

import structlog
from sqlalchemy import text

from rag_core.adapters.postgres import Database
from rag_core.adapters.row_writer import RowWriter

log = structlog.get_logger()

INSERT = text("""
INSERT INTO log_events (level, source, component, event, fields)
VALUES (:level, 'app', :component, :event, CAST(:fields AS jsonb))
""")


class PostgresEventLog:
    def __init__(self, db: Database) -> None:
        self._writer = RowWriter(db, INSERT, "event_log")

    @property
    def pending(self) -> int:
        """Rows waiting to be inserted."""
        return self._writer.pending

    @property
    def rearm_pending(self) -> int:
        """A burst of dropped rows ends when the pending rows fall below this."""
        return self._writer.rearm_pending

    def write(self, level: str, component: str, event: str, fields: dict[str, Any]) -> None:
        params = {"level": level, "component": component, "event": event, "fields": json.dumps(fields)}
        self._writer.write(params, component=component, event_name=event)

    async def drain(self, timeout: float | None = None) -> None:
        await self._writer.drain(timeout)


class LogEventLog:
    """The EventLog port as log lines: an eval run's cooldowns, never a `log_events` row."""

    def write(self, level: str, component: str, event: str, fields: dict[str, Any]) -> None:
        getattr(log, level.lower(), log.info)(event, component=component, **fields)

    async def drain(self, timeout: float | None = None) -> None:
        return None
