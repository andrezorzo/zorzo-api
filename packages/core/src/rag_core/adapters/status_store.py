"""The gateway state's row, `gateway_states` (F02-T07; LLD "4. Data", "Concurrency and idempotency")."""

import json
from datetime import UTC, datetime

from sqlalchemy import text

from rag_core.adapters.postgres import Database
from rag_core.ports import ActiveCooldown, GatewayStateRow

# One statement: another process's write always lands (a restart, even with a clock that went back); the same
# process's lands only with a higher sequence, so a late write never replaces a newer one. `id` takes its
# database default (1), the table's only row.
WRITE = text("""
INSERT INTO gateway_states AS g
    (process_id, seq, taken_at, fresh_until, mode, reason, cooldowns, models_sha256)
VALUES
    (:process_id, :seq, :taken_at, :fresh_until, :mode, :reason, CAST(:cooldowns AS jsonb), :models_sha256)
ON CONFLICT (id) DO UPDATE SET
    process_id = excluded.process_id,
    seq = excluded.seq,
    taken_at = excluded.taken_at,
    fresh_until = excluded.fresh_until,
    mode = excluded.mode,
    reason = excluded.reason,
    cooldowns = excluded.cooldowns,
    models_sha256 = excluded.models_sha256
WHERE g.process_id <> excluded.process_id OR g.seq < excluded.seq
""")


def _utc(moment: datetime) -> str:
    """ISO 8601 in UTC with `Z`, as the row's cooldowns hold times."""
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _cooldown(cooldown: ActiveCooldown) -> dict[str, str]:
    return {
        "stage": cooldown.stage,
        "provider": cooldown.provider,
        "model": cooldown.model,
        "status": cooldown.status,
        "started_at": _utc(cooldown.started_at),
        "until": _utc(cooldown.until),
    }


class PostgresStatusStore:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def write(self, row: GatewayStateRow) -> None:
        params = {
            "process_id": row.process_id,
            "seq": row.seq,
            "taken_at": row.taken_at,
            "fresh_until": row.fresh_until,
            "mode": row.mode,
            "reason": row.reason,
            "cooldowns": json.dumps([_cooldown(c) for c in row.cooldowns]),
            "models_sha256": row.models_sha256,
        }
        async with self.db.short_transaction() as conn:
            await conn.execute(WRITE, params)
