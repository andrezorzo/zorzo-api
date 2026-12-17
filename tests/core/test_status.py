"""F02-T07 AC2: the gateway state the API keeps current for the dashboard (`gateway_states`), written by the
`StatusReporter` from a real gateway (the fake OpenRouter server, a real budget row) through the Postgres
store.

The refresh is shortened through the reporter's constructor, never by sleeping the real `STATUS_REFRESH`.
"""

import asyncio
import itertools
import uuid
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg
import pytest
from psycopg.rows import dict_row
from rag_core.adapters.postgres import Database
from rag_core.adapters.status_store import PostgresStatusStore
from rag_core.ports import Cooldown, GatewayStateRow, StoreUnavailableError
from rag_core.services.gateway import ModelGateway, RequestSpend
from rag_core.services.status import STATUS_REFRESH_S, STATUS_STALE_AFTER_S, StatusReporter

from tests.conftest import reset_tables, seed_budget
from tests.core.test_gateway import MESSAGES, A, make_gateway
from tests.fakes.agent import LIMITS
from tests.fakes.alerter import RecordingAlerter
from tests.fakes.openrouter import FakeOpenRouter

SHA = "ab" * 32  # any SHA-256: the reporter writes what it is given
QUICK_REFRESH_S = 0.1
WAIT_S = 3.0  # how long a test waits for the loop's next write before failing
POLL_S = 0.02
COOLED_FOR_S = 0.3  # a 401 sends no Retry-After: the Router's `BREAKER_COOLDOWN` applies
STATE_TABLES = ("gateway_states", "budget_daily", "alert_states", "log_events")
FAILED_TAKE_WATCH_S = 0.5  # how long a failed take is watched, against the quick refresh
SPACING_FACTOR = (
    0.9  # tries are at least this share of a refresh apart: the clock and the sleep are not exact
)


@dataclass
class Rig:
    db: Database
    url: str
    store: PostgresStatusStore
    gateways: list[ModelGateway]

    def gateway(self, fake: FakeOpenRouter | None = None, **limits: Any) -> ModelGateway:
        fake = fake or FakeOpenRouter()
        gateway = make_gateway(self.db, fake, RecordingAlerter(), LIMITS.model_copy(update=limits))
        self.gateways.append(gateway)
        return gateway

    def reporter(self, gateway: ModelGateway, refresh_s: float = STATUS_REFRESH_S) -> StatusReporter:
        return StatusReporter(gateway, self.store, SHA, refresh_s=refresh_s)

    def row(self) -> dict[str, Any] | None:
        with psycopg.connect(self.url, row_factory=dict_row) as conn:
            return conn.execute("SELECT * FROM gateway_states").fetchone()

    def row_required(self) -> dict[str, Any]:
        row = self.row()
        assert row is not None, "no gateway state written"
        return row

    def events(self) -> list[str]:
        with psycopg.connect(self.url) as conn:
            return [r[0] for r in conn.execute("SELECT event FROM log_events ORDER BY id")]

    async def until(self, check: Callable[[dict[str, Any]], bool]) -> dict[str, Any]:
        """The row once `check` holds for it, within `WAIT_S`."""
        loop = asyncio.get_running_loop()
        ends_at = loop.time() + WAIT_S
        while loop.time() < ends_at:
            row = await asyncio.to_thread(self.row)
            if row is not None and check(row):
                return row
            await asyncio.sleep(POLL_S)
        raise AssertionError(f"the row never matched; last: {self.row()}")


@pytest.fixture
async def rig(database_url: str) -> AsyncIterator[Rig]:
    reset_tables(database_url, *STATE_TABLES)
    db = Database(database_url)
    rig = Rig(db, database_url, PostgresStatusStore(db), [])
    yield rig
    for gateway in rig.gateways:
        await gateway.close()
    await db.close()
    reset_tables(database_url, *STATE_TABLES)


def scripted(gateway: ModelGateway, *looks: dict[str, Cooldown]) -> None:
    """The Router's cooldowns as the given looks, one per read, the last one repeated."""
    remaining = list(looks)

    async def cooldowns() -> dict[str, Cooldown]:
        return remaining.pop(0) if len(remaining) > 1 else remaining[0]

    gateway.models.cooldowns = cooldowns  # type: ignore[method-assign]


def at(epoch_s: float) -> str:
    """An epoch time as the row writes it: ISO 8601 UTC with `Z`."""
    return datetime.fromtimestamp(epoch_s, UTC).isoformat().replace("+00:00", "Z")


ENTRY = f"answer:openrouter/{A}"


def test_the_refresh_is_shorter_than_the_staleness_limit() -> None:
    assert STATUS_REFRESH_S < STATUS_STALE_AFTER_S


async def test_the_state_holds_the_mode_and_the_cooldowns_as_taken(rig: Rig) -> None:
    gateway = rig.gateway()
    scripted(gateway, {ENTRY: Cooldown("429", 1000.0, 30.0)})
    reporter = rig.reporter(gateway)
    await reporter.report()
    row = rig.row_required()
    assert (row["process_id"], row["seq"], row["mode"], row["reason"]) == (
        reporter.process_id,
        1,
        "normal",
        None,
    )
    assert row["cooldowns"] == [
        {
            "stage": "answer",
            "provider": "openrouter",
            "model": A,
            "status": "429",
            "started_at": at(1000.0),
            "until": at(1030.0),
        }
    ]
    assert row["fresh_until"] - row["taken_at"] == timedelta(seconds=STATUS_STALE_AFTER_S)
    assert row["models_sha256"] == SHA


async def test_a_new_processs_first_state_replaces_the_old_ones(rig: Rig) -> None:
    old = rig.gateway()
    scripted(old, {ENTRY: Cooldown("429", 1000.0, 30.0)})
    old_reporter = rig.reporter(old)
    for _ in range(3):  # the old process had written a few states
        await old_reporter.report()
    new_reporter = rig.reporter(rig.gateway())
    await new_reporter.report()  # its first state: sequence 1, below the old process's 3
    row = rig.row_required()
    assert (row["process_id"], row["seq"], row["cooldowns"]) == (new_reporter.process_id, 1, [])


async def test_a_cooldown_renewed_for_the_same_cause_shows_its_new_end(rig: Rig) -> None:
    gateway = rig.gateway()
    # Renewed at 1010 s for another 429, while the first ran until 1030 s: the same cooldown, a new end.
    scripted(gateway, {ENTRY: Cooldown("429", 1000.0, 30.0)}, {ENTRY: Cooldown("429", 1010.0, 30.0)})
    reporter = rig.reporter(gateway)
    await reporter.report()
    await reporter.report()
    await gateway.drain()
    row = rig.row_required()
    assert [(c["started_at"], c["until"]) for c in row["cooldowns"]] == [(at(1010.0), at(1040.0))]
    assert rig.events() == ["cooldown_started"]  # no new row for the renewal (LLD "6.6 Circuit breaker")


async def test_a_renewal_wakes_the_writer(rig: Rig) -> None:
    gateway = rig.gateway()
    scripted(gateway, {ENTRY: Cooldown("429", 1000.0, 30.0)}, {ENTRY: Cooldown("429", 1010.0, 30.0)})
    reporter = rig.reporter(gateway, refresh_s=STATUS_STALE_AFTER_S)  # no timed refresh within the test
    reporter.start()
    try:
        await rig.until(lambda row: row["seq"] == 1)
        await gateway.mode()  # a look at the Router (a question would do the same) sees the renewal
        row = await rig.until(lambda row: row["seq"] == 2)
        assert row["cooldowns"][0]["until"] == at(1040.0)
    finally:
        await reporter.stop(WAIT_S)


async def test_the_state_is_written_again_with_nothing_happening(rig: Rig) -> None:
    reporter = rig.reporter(rig.gateway(), refresh_s=QUICK_REFRESH_S)
    reporter.start()
    try:
        first = await rig.until(lambda row: row["seq"] == 1)
        second = await rig.until(lambda row: row["seq"] >= 2)
        assert second["taken_at"] > first["taken_at"]
    finally:
        await reporter.stop(WAIT_S)


async def test_a_cooldown_that_runs_out_leaves_the_next_state(rig: Rig) -> None:
    fake = FakeOpenRouter()
    gateway = rig.gateway(fake, breaker_cooldown=COOLED_FOR_S)
    fake.script(A, "unauthorized")
    deadline = asyncio.get_running_loop().time() + WAIT_S
    await gateway.complete("answer", MESSAGES, deadline_at=deadline, spend=RequestSpend(0))  # A cools
    reporter = rig.reporter(gateway, refresh_s=QUICK_REFRESH_S)
    reporter.start()
    try:
        cooling = await rig.until(lambda row: bool(row["cooldowns"]))
        assert [c["model"] for c in cooling["cooldowns"]] == [A]
        ended = await rig.until(lambda row: row["seq"] > cooling["seq"] and not row["cooldowns"])
        assert ended["mode"] == "normal"
    finally:
        await reporter.stop(WAIT_S)


async def test_a_new_utc_day_ends_the_budgets_degraded_mode_in_the_next_state(rig: Rig) -> None:
    seed_budget(rig.url, 0.10, paid_disabled=True, degraded=True)  # today's budget at the cap
    gateway = rig.gateway()
    today = datetime.now(UTC)
    gateway.clock = lambda: today
    reporter = rig.reporter(gateway)
    await reporter.report()
    row = rig.row_required()
    assert (row["mode"], row["reason"]) == ("degraded", "budget_exhausted")
    gateway.clock = lambda: today + timedelta(days=1)  # past 00:00 UTC: tomorrow has no row yet
    await reporter.report()
    row = rig.row_required()
    assert (row["mode"], row["reason"]) == ("normal", None)


async def test_a_late_write_never_replaces_a_newer_one_of_the_same_process(rig: Rig) -> None:
    now = datetime.now(UTC)
    first = GatewayStateRow(
        process_id=uuid.uuid4(),
        seq=2,
        taken_at=now,
        fresh_until=now + timedelta(seconds=STATUS_STALE_AFTER_S),
        mode="normal",
        reason=None,
        cooldowns=(),
        models_sha256=SHA,
    )
    await rig.store.write(first)
    await rig.store.write(replace(first, seq=1, mode="degraded", reason="models_unavailable"))
    row = rig.row_required()
    assert (row["seq"], row["mode"]) == (2, "normal")
    other = replace(first, process_id=uuid.uuid4(), seq=1, mode="degraded", reason="quota_exhausted")
    await rig.store.write(other)  # another process always replaces the row
    row = rig.row_required()
    assert (row["process_id"], row["seq"], row["reason"]) == (
        other.process_id,
        1,
        "quota_exhausted",
    )


async def test_a_cooldown_that_ends_in_search_only_mode_leaves_the_next_state(rig: Rig) -> None:
    gateway = rig.gateway()
    scripted(gateway, {ENTRY: Cooldown("429", 1000.0, 30.0)}, {})  # the cooldown ends after the first look
    reporter = rig.reporter(gateway)
    await reporter.report()
    assert [c["model"] for c in rig.row_required()["cooldowns"]] == [A]
    seed_budget(rig.url, 0.10, paid_disabled=True, degraded=True)  # today's budget at the cap: search-only
    await reporter.report()
    row = rig.row_required()
    assert (row["reason"], row["cooldowns"]) == ("budget_exhausted", [])


class FailingOnce:
    """A store whose first write fails with an error nobody planned for, then writes as the real one."""

    def __init__(self, store: PostgresStatusStore) -> None:
        self.store = store
        self.failed = False

    async def write(self, row: GatewayStateRow) -> None:
        if not self.failed:
            self.failed = True
            raise ValueError("unexpected")
        await self.store.write(row)


async def test_a_change_that_arrives_during_a_failed_take_shows_in_a_later_state(rig: Rig) -> None:
    gateway = rig.gateway()
    scripted(gateway, {ENTRY: Cooldown("429", 1000.0, 30.0)})  # the cooldown noted while the take fails
    real_mode = gateway.mode
    failures: list[Exception] = []

    async def failing_once() -> Any:
        if not failures:
            failures.append(StoreUnavailableError("OperationalError"))
            raise failures[0]
        return await real_mode()

    gateway.mode = failing_once  # type: ignore[method-assign]
    gateway.cooldowns_changed.set()  # a change the failed take can't report
    reporter = rig.reporter(gateway, refresh_s=QUICK_REFRESH_S)
    reporter.start()
    try:
        row = await rig.until(lambda row: bool(row["cooldowns"]))  # within WAIT_S: a few refreshes
        assert len(failures) == 1 and [c["model"] for c in row["cooldowns"]] == [A]
    finally:
        await reporter.stop(WAIT_S)


async def test_an_unexpected_error_doesnt_end_the_loop(rig: Rig) -> None:
    store = FailingOnce(rig.store)
    reporter = StatusReporter(rig.gateway(), store, SHA, refresh_s=QUICK_REFRESH_S)
    reporter.start()
    try:
        row = await rig.until(lambda row: row["seq"] >= 2)  # the first state failed; the next tick wrote
        assert store.failed and row["process_id"] == reporter.process_id
    finally:
        await reporter.stop(WAIT_S)


@pytest.mark.parametrize(
    "error", [StoreUnavailableError("OperationalError"), ValueError("unexpected")], ids=["store", "bug"]
)
async def test_a_failed_take_waits_a_refresh_before_the_next(rig: Rig, error: Exception) -> None:
    gateway = rig.gateway()
    tries: list[float] = []

    async def failing_mode() -> None:
        tries.append(asyncio.get_running_loop().time())
        await asyncio.sleep(0)  # a real failure awaits the database first: the loop gets to run the test
        raise error

    gateway.mode = failing_mode  # type: ignore[method-assign]
    gateway.cooldowns_changed.set()  # a change the failed take can't report
    reporter = rig.reporter(gateway, refresh_s=QUICK_REFRESH_S)
    reporter.start()
    try:
        await asyncio.sleep(FAILED_TAKE_WATCH_S)
    finally:
        await reporter.stop(WAIT_S)
    assert 1 <= len(tries) <= FAILED_TAKE_WATCH_S / QUICK_REFRESH_S + 1  # one per refresh, never a tight loop
    assert all(b - a >= QUICK_REFRESH_S * SPACING_FACTOR for a, b in itertools.pairwise(tries))
