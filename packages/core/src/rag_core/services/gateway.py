"""Model gateway (ADR 0007, ADR 0016, LLD "Components and dependencies"): every model call goes through a
stage's chain.

The gateway walks the chain: each free entry not cooling down, through the LiteLLM Router (timeouts and
cooldowns: LLD "6.6 Circuit breaker"); then the paid entry, if its estimate fits in what the day and the
request have left (LLD "6.2 Daily budget"): reserved in Postgres before the call, settled after it. An eval
run's gateway may walk the paid entry first, then the free ones (`paid_first`, LLD "6.12 Eval run", "Spend").
Every call runs under the caller's deadline; an exhausted chain raises `ModelsUnavailableError`.
"""

import asyncio
import contextlib
import math
import time
from collections import Counter
from collections.abc import AsyncGenerator, AsyncIterator, Awaitable, Callable, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Final, Literal, get_args

import structlog
from langchain_core.utils.json import parse_json_markdown
from pydantic import BaseModel, ValidationError

from rag_core.background import BackgroundTasks
from rag_core.events import DegradedReason
from rag_core.limits import Limits
from rag_core.models_config import Entry, ModelsConfig, StageName, entry_id
from rag_core.ports import (
    ActiveCooldown,
    Budget,
    ChatResult,
    ContextTooLongError,
    Cooldown,
    CoolingDownError,
    EventLog,
    ModelRouter,
    ProviderError,
    RateLimitedError,
    StoreUnavailableError,
)
from rag_core.services.alerts import Alerts

log = structlog.get_logger()

CHARS_PER_TOKEN = 3  # conservative for English and Portuguese, no tokenizer (LLD "6.2 Daily budget")
# An empty answer or a schema miss is the model's, not the provider's: a free entry gets one more try before
# the chain moves on, and a miss never cools an entry (LLD "6.6 Circuit breaker").
ATTEMPTS_PER_FREE_ENTRY = 2
RATE_LIMITED = "429"
# When the request's deadline, not the stage timeout, bounds a call, the call's own timeout is set this
# much past it, so the gateway's guard cuts the call at the deadline as a cancellation: running out of the
# request's time is never the entry's failure. A stage timeout fires first and counts.
DEADLINE_MARGIN_S = 1.0
# The estimate already assumes the longest answer, so a settle past this multiple of it is a provider's bug
# (a unit change, a broken count): it settles at the multiple (LLD "6.2 Daily budget").
MAX_COST_OVER_ESTIMATE = 2
# The background work gets this long at shutdown, its three kinds at once, plus a short wait for what it
# cancels (`CANCEL_WAIT_S`): Docker kills the container 10 s after SIGTERM.
SHUTDOWN_DRAIN_S = 6.0
STREAM_CALL = "answer"  # a streamed answer's call record name; a schema-bound call's is its caller's
# Why a call to an entry didn't answer validly, as the per-call stats count it (LLD "6.12 Eval run").
FailureKind = Literal["rate_limited", "timeout", "empty", "schema_miss", "other"]
FAILURE_KINDS: tuple[FailureKind, ...] = get_args(FailureKind)
Outcome = FailureKind | Literal["ok"]  # how a call record's request ended
OK: Final[Outcome] = "ok"  # a call record's outcome when the entry answered, and validly
# A caller waiting out a cooldown (`wait_out_cooldown`) sleeps this much past its end, so the Router's own
# expiry (set a moment later) has passed when it asks again.
COOLDOWN_MARGIN_S = 1.0


class Why(StrEnum):
    """Why an entry didn't answer. The first four are what the trace records (`Completion.fallback_reason`);
    not here: `budget` and `request_cap`, the reasons for skipping the paid entry. It is last in the chain, so
    no later entry answers with them (see F01-T13's plan, AC5); a paid-first walk skipping it never tried it,
    so it gives no reason either (F02-T15). `OUT_OF_TIME` ends the walk: nothing answers after it."""

    COOLING_DOWN = "cooling_down"
    RATE_LIMITED = "rate_limited"
    TIMEOUT = "timeout"
    FAILED = "failed"
    OUT_OF_TIME = "out_of_time"


def _reason(exc: BaseException) -> Why:
    """Why a failed call didn't answer, as the trace names it."""
    if isinstance(exc, CoolingDownError):
        return Why.COOLING_DOWN
    if isinstance(exc, RateLimitedError):
        return Why.RATE_LIMITED
    return Why.TIMEOUT if isinstance(exc, TimeoutError) else Why.FAILED


@dataclass(frozen=True)
class CallRecord:
    """One request to an entry: its id (`entry_id`), the call (the name its caller gave, or `STREAM_CALL`),
    how it ended (`OK` or a `FailureKind`), the tokens it wrote and how long it took."""

    entry: str
    call: str
    outcome: Outcome
    tokens_out: int
    seconds: float


@dataclass(frozen=True)
class EntryStats:
    requests: int
    successes: int
    failures: Mapping[FailureKind, int]  # every kind, 0 included
    latencies_s: tuple[float, ...]  # of every request, in call order


@dataclass(frozen=True)
class CallStats:
    """A snapshot of the gateway's call records, in call order (`ModelGateway.stats`)."""

    calls: tuple[CallRecord, ...]

    def entry(self, entry: str) -> EntryStats:
        """The entry's requests, successes, failures by kind and latencies."""
        mine = [c for c in self.calls if c.entry == entry]
        failed = Counter(c.outcome for c in mine if c.outcome != OK)
        return EntryStats(
            requests=len(mine),
            successes=sum(c.outcome == OK for c in mine),
            failures=MappingProxyType({kind: failed[kind] for kind in FAILURE_KINDS}),
            latencies_s=tuple(c.seconds for c in mine),
        )


_FAILURE_KIND_BY_WHY: Mapping[Why, FailureKind] = {Why.RATE_LIMITED: "rate_limited", Why.TIMEOUT: "timeout"}


def _failure_kind(exc: BaseException) -> FailureKind:
    return _FAILURE_KIND_BY_WHY.get(_reason(exc), "other")


class ModelsUnavailableError(Exception):
    """The stage's chain is exhausted: every entry failed or was skipped. `reason` is why the last entry tried
    didn't answer, or None when none was tried (F05-T33: the local rerank level's fallback reason)."""

    def __init__(self, *args: object, reason: "Why | None" = None) -> None:
        super().__init__(*args)
        self.reason = reason


@dataclass(frozen=True)
class Usage:
    tokens_in: int
    tokens_out: int


def _failure_label(exc: BaseException) -> str:
    """What a failed call's log line says: a provider error's kind (`http 429`, `timeout`; by contract never
    the request or the response), else the exception's type. Never `str(exc)` of a library error: a provider
    may echo the prompt, and the prompt carries the canary."""
    return str(exc) if isinstance(exc, ProviderError) else type(exc).__name__


@dataclass(frozen=True)
class Completion:
    text: str
    parsed: BaseModel | None
    usage: Usage
    cost_usd: float
    provider: str
    model: str
    # Why the last earlier entry of the stage's chain didn't answer (`FALLBACK_REASONS`); None when the
    # first entry tried answered.
    fallback_reason: str | None = None
    # The provider OpenRouter says served the call, or "unreported"; None off an OpenRouter-kind provider and
    # for a stream (F03-T09). A name as OpenRouter writes it: never shown to a visitor.
    served_by: str | None = None


@dataclass(frozen=True)
class RerankResult:
    """The `rerank` stage's scores, one per document in their order, with the entry that answered, its cost
    (a paid entry's estimate: LLD "6.2 Daily budget") and why the last earlier entry didn't answer."""

    scores: list[float]
    provider: str
    model: str
    cost_usd: float
    fallback_reason: str | None = None


@dataclass
class _RerankWalk:
    """One `rerank` call's walk of the stage: when its shared window ends (None until its first call) and
    why the last entry tried didn't answer."""

    deadline_at: float
    window_ends_at: float | None = None
    why: Why | None = None

    def ends_at(self) -> float:
        return min(self.deadline_at, self.window_ends_at or math.inf)


@dataclass
class RequestSpend:
    """One request's paid spend against `REQUEST_COST_CAP_USD`; reservations count until they settle."""

    cap: float
    spent: float = 0.0

    def fits(self, estimate: float) -> bool:
        return self.spent + estimate <= self.cap


@dataclass
class _Outcome:
    """How one stream ended: with an answer, with the model's miss (neither field set), or failed."""

    completion: Completion | None = None
    failed: bool = False
    # Why this entry didn't answer, when it didn't: None for a paid entry that wasn't called (no paid entry,
    # no time, or its reservation didn't fit), so it gives the next entry no fallback reason.
    reason: Why | None = Why.FAILED


@dataclass
class _Reservation:
    """The paid entry's estimate, reserved against the request and the day."""

    stage: StageName
    entry: Entry
    estimate: float
    day: date
    spend: RequestSpend


class ModelGateway:
    def __init__(
        self,
        config: ModelsConfig,
        models: ModelRouter,
        budget: Budget,
        alerts: Alerts,
        event_log: EventLog,
        limits: Limits,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        record_calls: bool = False,
        paid_first: bool = False,
    ) -> None:
        """`record_calls` keeps a record of every request to an entry, in memory, for `stats`: an eval run's
        gateway sets it; the API's doesn't, so its memory stays bounded. `paid_first` walks each stage's paid
        entry first, then the free ones in the chain's order: only an eval run's gateway sets it (LLD "6.12
        Eval run", "Spend"); the API's walks the free entries first."""
        self.config = config
        self.models = models
        self.budget = budget
        self.alerts = alerts
        self.event_log = event_log
        self.limits = limits
        self.clock = clock
        self._timeouts: dict[StageName, float] = {
            "route": limits.timeout_route,
            "rerank": limits.timeout_rerank,
            "answer": limits.timeout_answer,
            "judge": limits.timeout_judge,
        }
        self._cooling: dict[str, Cooldown] = {}
        # Set whenever a look at the Router finds the cooldowns changed (one started, ended or was renewed):
        # it wakes the gateway state's writer (F02-T07, LLD "6.6 Circuit breaker").
        self.cooldowns_changed = asyncio.Event()
        self._background = BackgroundTasks()
        self._calls: list[CallRecord] | None = [] if record_calls else None
        self.paid_first = paid_first

    # -- operations ---------------------------------------------------------------------------------------

    async def complete(
        self,
        stage: StageName,
        messages: list[dict[str, str]],
        *,
        schema: type[BaseModel] | None = None,
        deadline_at: float,
        spend: RequestSpend,
        call: str | None = None,
        on_reply: Callable[[str | None], None] | None = None,
    ) -> Completion:
        """`call` names the request in its call record (`stats`): the stage's name by default. `on_reply` is
        told the `served_by` of each reply received, whether or not it validates (F03-T09); a call that fails
        with no reply doesn't tell it."""
        json_schema = schema.model_json_schema() if schema is not None else None
        call = call or stage
        chain = self.config.stage(stage)
        await self._note_cooldowns()
        why: Why | None = None
        if self.paid_first:
            paid = await self._complete_paid(
                stage, messages, schema, json_schema, deadline_at, spend, call, on_reply
            )
            if isinstance(paid, Completion):
                return paid
            why = paid
        for entry in chain.free:
            for _ in range(ATTEMPTS_PER_FREE_ENTRY):
                if (skip := self._skip(stage, entry, deadline_at)) is not None:
                    why = skip if skip is Why.COOLING_DOWN else why
                    break
                started = time.perf_counter()
                try:
                    async with asyncio.timeout_at(deadline_at):
                        result = await self.models.complete(
                            entry_id(stage, entry),
                            messages,
                            max_tokens=chain.max_tokens,
                            schema=json_schema,
                            timeout=self._time_for(stage, deadline_at),
                        )
                except (ProviderError, TimeoutError) as exc:
                    self._failed(stage, exc, entry=entry, call=call, started=started)
                    why = _reason(exc)
                    break
                finally:
                    await self._note_cooldowns()
                if on_reply is not None:
                    on_reply(result.served_by)
                completion = self._answered(stage, entry, call, result, schema, 0.0, started)
                if completion is not None:
                    return replace(completion, fallback_reason=why)
            else:  # the entry's attempts all ended in the model's miss: that is why the next entry is called
                why = Why.FAILED
        if not self.paid_first:
            paid = await self._complete_paid(
                stage, messages, schema, json_schema, deadline_at, spend, call, on_reply
            )
            if isinstance(paid, Completion):
                return replace(paid, fallback_reason=why)
        raise ModelsUnavailableError(stage)

    async def stream(
        self,
        stage: StageName,
        messages: list[dict[str, str]],
        *,
        deadline_at: float,
        spend: RequestSpend,
        valid: Callable[[str], bool] | None = None,
    ) -> AsyncGenerator[str | Completion]:
        """Yields the answer's text as it comes, then its `Completion`.

        `valid` tells whether a whole answer is what the caller asked for (a stream has no schema): one it
        rejects is still yielded, and its call record (`stats`) says it was a schema miss.

        The answer starts with the model's first real text (leading whitespace is held back until then). A
        failure, or a stream that ends with no text, before it falls to the next entry; a failure after it
        raises `ModelsUnavailableError`, and the caller keeps the text it was given.
        """
        chain = self.config.stage(stage)
        await self._note_cooldowns()
        why: Why | None = None
        if self.paid_first:
            outcome = _Outcome()
            async for text in self._stream_paid(stage, messages, deadline_at, spend, valid, outcome):
                yield text
            if outcome.completion is not None:
                yield outcome.completion
                return
            why = outcome.reason
        for entry in chain.free:
            for _ in range(ATTEMPTS_PER_FREE_ENTRY):
                if (skip := self._skip(stage, entry, deadline_at)) is not None:
                    why = skip if skip is Why.COOLING_DOWN else why
                    break
                chunks = self.models.stream(
                    entry_id(stage, entry),
                    messages,
                    max_tokens=chain.max_tokens,
                    timeout=self._time_for(stage, deadline_at),
                )
                outcome = _Outcome()
                try:
                    async for text in self._relay(
                        stage, entry, chunks, deadline_at, outcome, reservation=None, valid=valid
                    ):
                        yield text
                finally:
                    await self._note_cooldowns()
                if outcome.completion is not None:
                    yield replace(outcome.completion, fallback_reason=why)
                    return
                if outcome.failed:  # the provider's failure: next entry; a model miss gets another try
                    why = outcome.reason
                    break
            else:  # the entry's attempts all ended in the model's miss
                why = Why.FAILED
        if not self.paid_first:
            outcome = _Outcome()
            async for text in self._stream_paid(stage, messages, deadline_at, spend, valid, outcome):
                yield text
            if outcome.completion is not None:
                yield replace(outcome.completion, fallback_reason=why)
                return
        raise ModelsUnavailableError(stage)

    async def rerank(
        self, query: str, documents: list[str], *, deadline_at: float, spend: RequestSpend
    ) -> RerankResult:
        """Scores per document from the `rerank` stage's chain: its free entries, then its paid one (the paid
        one first with `paid_first`), reserved like any paid entry (ADR 0022). `ModelsUnavailableError`, with
        why the last entry tried didn't answer, sends the caller to the local level.

        The whole stage gets one `TIMEOUT_RERANK`, from its first call: the local level must still have time
        after it. A cut at the window's end counts against the first call's entry (its own stage timeout ran
        out), never against a later one (the time was spent before it), nor a cut at the request's deadline.
        """
        chain = self.config.stage("rerank")
        paid = [chain.paid] if chain.paid is not None else []
        order = [*paid, *chain.free] if self.paid_first else [*chain.free, *paid]
        walk = _RerankWalk(deadline_at)
        await self._note_cooldowns()
        for entry in order:
            answered = await self._rerank_entry(entry, query, documents, walk, spend)
            if answered is not None:
                scores, cost = answered
                return RerankResult(scores, entry.provider, entry.model, cost, walk.why)
        raise ModelsUnavailableError("rerank", reason=walk.why)

    async def _rerank_entry(
        self, entry: Entry, query: str, documents: list[str], walk: _RerankWalk, spend: RequestSpend
    ) -> tuple[list[float], float] | None:
        """One entry's scores and cost, or None, with `walk.why` set when it was tried and didn't answer. A
        paid entry reserves first: a refused reservation skips it with no reason."""
        if (skip := self._skip("rerank", entry, walk.ends_at())) is not None:
            walk.why = skip if skip is Why.COOLING_DOWN else walk.why
            return None
        reservation = None
        if entry.paid:
            reservation = await self._reserve("rerank", entry, _rerank_chars(query, documents), spend)
            if reservation is None:
                return None
        loop = asyncio.get_running_loop()
        first = walk.window_ends_at is None
        if walk.window_ends_at is None:  # tested again, not `first`, so mypy narrows it
            walk.window_ends_at = loop.time() + self._timeouts["rerank"]
        ends_at = walk.ends_at()
        entry_key = entry_id("rerank", entry)
        guard = asyncio.timeout_at(ends_at)
        started = time.perf_counter()
        try:
            async with guard:
                scores = await self.models.rerank(
                    entry_key, query, documents, timeout=ends_at - loop.time() + DEADLINE_MARGIN_S
                )
        except BaseException as exc:
            if reservation is not None:  # refused at 0; anything that may have run keeps its estimate
                await self._settle_failure(reservation, exc)
            if isinstance(exc, CoolingDownError):
                self._failed("rerank", exc)
                if first:  # refused without a request (a cooldown this request hadn't seen): no window yet
                    walk.window_ends_at = None
            elif isinstance(exc, ProviderError | TimeoutError):
                # The call's own timeout is set past the guard, so only the guard cuts on time: that cut
                # counts here, once, when it was the first call's own stage timeout.
                cut = isinstance(exc, TimeoutError) and isinstance(exc.__cause__, asyncio.CancelledError)
                if cut and guard.expired() and first and walk.window_ends_at <= walk.deadline_at:
                    self.models.strike(entry_key)
                self._failed("rerank", exc, entry=entry, call="rerank", started=started)
            else:
                raise
            walk.why = _reason(exc)
            return None
        finally:
            await self._note_cooldowns()
        cost = 0.0
        if reservation is not None:
            # LiteLLM's rerank response drops OpenRouter's `usage`, so a success settles at its estimate.
            cost = reservation.estimate
            await self._settle(reservation, cost)
        self._record("rerank", entry, "rerank", OK, 0, started)
        return scores, cost

    async def mode(self) -> DegradedReason | None:
        """None when questions can be answered by the models now; otherwise why they go search-only.

        Raises `StoreUnavailableError` when the budget row can't be read.
        """
        state = await self.budget.state(self.clock().date())
        # The alert opens when the day's paid entries stop (the cutoff), since reservations keep the spend
        # from reaching the cap itself; it closes on a new UTC day (LLD "6.10 Alerts").
        if state == "normal":
            self.alerts.clear_soon("budget_exhausted")
        else:
            cap = self.limits.daily_budget_usd
            self.alerts.raise_soon(
                "budget_exhausted",
                f"today's paid budget (US${cap}) reached the cutoff; paid entries are off until 00:00 UTC"
                if state == "paid_disabled"
                else f"today's budget of US${cap} is spent; questions go search-only",
                severity=0 if state == "paid_disabled" else 1,  # search-only: told within a minute
            )
        # Looked at in every mode, so the cooldowns the gateway holds and reports never outlive the Router's,
        # and `providers_down` closes once a free entry is back, search-only mode included.
        await self._note_cooldowns()
        answer = self.config.stage("answer")
        cooling = [self._cooling.get(entry_id("answer", e)) for e in answer.free]
        all_cooling = bool(cooling) and all(c is not None for c in cooling)
        if not all_cooling:
            self.alerts.clear_soon("providers_down")
        else:
            message = f"every free answer entry ({len(answer.free)}) is cooling down"
            self.alerts.raise_soon("providers_down", message)
        if state == "degraded":
            return "budget_exhausted"
        paid_can_run = (
            answer.paid is not None
            and state == "normal"
            and entry_id("answer", answer.paid) not in self._cooling
        )
        if (all_cooling or not answer.free) and not paid_can_run:
            limited = all_cooling and all(c is not None and c.status == RATE_LIMITED for c in cooling)
            return "quota_exhausted" if limited else "models_unavailable"
        return None

    def cooldowns(self) -> list[ActiveCooldown]:
        """The active cooldowns as the gateway last read them from the Router (after each call and in
        `mode()`), in models-file order: stage, then chain position."""
        active = []
        for stage, entry in self.config.entries():
            key = entry_id(stage, entry)
            cooldown = self._cooling.get(key)
            if cooldown is None:
                continue
            started_at = datetime.fromtimestamp(cooldown.started_at, UTC)
            active.append(
                ActiveCooldown(
                    stage=stage,
                    provider=entry.provider,
                    model=entry.model,
                    status=cooldown.status,
                    started_at=started_at,
                    until=started_at + timedelta(seconds=cooldown.length_s),
                    entry=key,
                )
            )
        return active

    async def drain(self, timeout: float | None = None) -> None:
        """Wait for the background work (settles of cancelled calls, alerts, cooldown rows), all of it within
        `timeout`."""
        # At once, each with the whole time: one kind stuck on the database can't take the others' time.
        drains = (self._background.drain, self.alerts.drain, self.event_log.drain)
        results = await asyncio.gather(*(drain(timeout) for drain in drains), return_exceptions=True)
        for name, result in zip(("settles", "alerts", "cooldown_rows"), results, strict=True):
            if isinstance(result, BaseException):  # a bug in one drain must not cut the others short
                log.error("drain_failed", work=name, error=type(result).__name__)

    async def close(self) -> None:
        """At shutdown: the background work, then every client the gateway owns (models, alerter)."""
        await self.drain(SHUTDOWN_DRAIN_S)
        for client in (self.models, self.alerts.alerter):
            try:  # one client failing to close doesn't keep the other open
                await client.close()
            except Exception as exc:
                log.warning("client_close_failed", client=type(client).__name__, error=type(exc).__name__)

    # -- calls --------------------------------------------------------------------------------------------

    def _skip(self, stage: StageName, entry: Entry, deadline_at: float) -> Why | None:
        """Why the entry isn't called (no time left, or it is cooling down); None when it can be."""
        if self._out_of_time(deadline_at):
            return Why.OUT_OF_TIME
        return Why.COOLING_DOWN if entry_id(stage, entry) in self._cooling else None

    async def _relay(
        self,
        stage: StageName,
        entry: Entry,
        chunks: AsyncIterator[str | ChatResult],
        deadline_at: float,
        outcome: _Outcome,
        reservation: _Reservation | None,
        valid: Callable[[str], bool] | None,
    ) -> AsyncIterator[str]:
        """Yields one stream's text and records in `outcome` how it ended (`valid`: `stream`'s).

        A failure before the text falls through (`outcome.failed`); after it, raises `ModelsUnavailableError`.
        Each read is bounded by the deadline on its own, never across a `yield`.
        """
        held: list[str] = []  # leading whitespace, held back until real text arrives
        wrote = False
        result = ChatResult("", 0, 0, billable_counts=False)
        started = time.perf_counter()  # the stream's request goes out on its first read
        try:
            while True:
                async with asyncio.timeout_at(deadline_at):
                    piece = await anext(chunks, None)
                if piece is None:
                    break
                if isinstance(piece, ChatResult):
                    result = piece
                elif wrote:
                    yield piece
                else:
                    held.append(piece)
                    if piece.strip():
                        wrote = True
                        yield "".join(held)
        except BaseException as exc:
            await _aclose(chunks)
            if reservation is not None:
                await self._settle_failure(reservation, exc)
            if isinstance(exc, ProviderError | TimeoutError):
                self._failed(stage, exc, entry=entry, call=STREAM_CALL, started=started)
                if wrote:
                    raise ModelsUnavailableError(f"{stage} failed after the first token") from exc
                outcome.failed = True
                outcome.reason = _reason(exc)
                return
            raise
        cost = 0.0 if reservation is None else await self._settle_success(reservation, result)
        if not wrote:
            # The stream ended with no text (a content filter, the tokens spent on reasoning): the model's
            # miss, which falls through like a schema miss.
            log.warning("model_empty_answer", stage=stage, model=entry.model)
            self._record(stage, entry, STREAM_CALL, "empty", result.tokens_out, started)
            return
        # Only a call record reads `valid`'s verdict, so `_record` asks for it only when recording.
        self._record(
            stage,
            entry,
            STREAM_CALL,
            lambda: OK if valid is None or valid(result.text) else "schema_miss",
            result.tokens_out,
            started,
        )
        usage = Usage(result.tokens_in, result.tokens_out)
        outcome.completion = Completion(result.text, None, usage, cost, entry.provider, entry.model)

    async def _complete_paid(
        self,
        stage: StageName,
        messages: list[dict[str, str]],
        schema: type[BaseModel] | None,
        json_schema: dict[str, Any] | None,
        deadline_at: float,
        spend: RequestSpend,
        call: str,
        on_reply: Callable[[str | None], None] | None = None,
    ) -> Completion | Why | None:
        """The paid entry's answer (`complete`'s; `json_schema`: `schema`'s), or why it didn't answer: None
        when it wasn't called (no paid entry, no time, or its reservation didn't fit), so it gives the next
        entry no fallback reason."""
        chain = self.config.stage(stage)
        reservation = await self._paid_reservation(stage, messages, deadline_at, spend)
        if not isinstance(reservation, _Reservation):
            return reservation
        paid = await self._paid_call(
            reservation,
            call,
            self.models.complete(
                entry_id(stage, reservation.entry),
                messages,
                max_tokens=chain.max_tokens,
                schema=json_schema,
                timeout=self._time_for(stage, deadline_at),
            ),
            deadline_at,
        )
        if isinstance(paid, Why):
            return paid
        result, started = paid
        if on_reply is not None:
            on_reply(result.served_by)
        cost = await self._settle_success(reservation, result)
        completion = self._answered(stage, reservation.entry, call, result, schema, cost, started)
        return Why.FAILED if completion is None else completion

    async def _stream_paid(
        self,
        stage: StageName,
        messages: list[dict[str, str]],
        deadline_at: float,
        spend: RequestSpend,
        valid: Callable[[str], bool] | None,
        outcome: _Outcome,
    ) -> AsyncIterator[str]:
        """Yields the paid entry's streamed text (`stream`'s) and records in `outcome` its completion, or why
        it didn't answer (`_Outcome.reason`; a model's miss keeps `FAILED`). A failure after the first token
        raises `ModelsUnavailableError`."""
        reservation = await self._paid_reservation(stage, messages, deadline_at, spend)
        if not isinstance(reservation, _Reservation):
            outcome.reason = reservation
            return
        chunks = self.models.stream(
            entry_id(stage, reservation.entry),
            messages,
            max_tokens=self.config.stage(stage).max_tokens,
            timeout=self._time_for(stage, deadline_at),
        )
        try:
            async for text in self._relay(
                stage, reservation.entry, chunks, deadline_at, outcome, reservation, valid
            ):
                yield text
        finally:
            await self._note_cooldowns()

    async def _paid_reservation(
        self, stage: StageName, messages: list[dict[str, str]], deadline_at: float, spend: RequestSpend
    ) -> _Reservation | Why | None:
        """The paid entry's reservation, when the stage has one, time is left and it isn't cooling down;
        otherwise `COOLING_DOWN` when it is cooling down (as a free entry's skip reports it), else None
        (no paid entry, no time, or its reservation didn't fit: not tried, so no fallback reason)."""
        paid = self.config.stage(stage).paid
        if paid is None:
            return None
        if (skip := self._skip(stage, paid, deadline_at)) is not None:
            return skip if skip is Why.COOLING_DOWN else None
        return await self._reserve(stage, paid, _prompt_chars(messages), spend)

    async def _paid_call(
        self, reservation: _Reservation, name: str, call: Awaitable[ChatResult], deadline_at: float
    ) -> tuple[ChatResult, float] | Why:
        """Await the paid call (`name`: its call record's); settle and record it on failure (why it failed)
        and leave the success to the caller, with when the call started (`time.perf_counter`), for its
        record."""
        started = time.perf_counter()
        try:
            async with asyncio.timeout_at(deadline_at):
                result = await call
        except BaseException as exc:
            await self._settle_failure(reservation, exc)
            if isinstance(exc, ProviderError | TimeoutError):
                self._failed(reservation.stage, exc, entry=reservation.entry, call=name, started=started)
                return _reason(exc)
            raise
        finally:
            await self._note_cooldowns()
        return result, started

    def _answered(
        self,
        stage: StageName,
        entry: Entry,
        call: str,
        result: ChatResult,
        schema: type[BaseModel] | None,
        cost: float,
        started: float,
    ) -> Completion | None:
        """`_completion`, with the request's record: answered, or the model's miss it found."""
        completion = self._completion(stage, entry, result, schema, cost)
        if completion is not None:
            outcome: Outcome = OK
        else:
            outcome = "empty" if not result.text.strip() else "schema_miss"
        self._record(stage, entry, call, outcome, result.tokens_out, started)
        return completion

    def _completion(
        self, stage: StageName, entry: Entry, result: ChatResult, schema: type[BaseModel] | None, cost: float
    ) -> Completion | None:
        """The answer, or None for the model's miss (an empty answer, a schema miss)."""
        if not result.text.strip():
            log.warning("model_empty_answer", stage=stage, model=entry.model)
            return None
        try:
            # JSON mode, or JSON inside a Markdown fence (LLD "6.4 Answer contract and verification").
            parsed = schema.model_validate(parse_json_markdown(result.text)) if schema is not None else None
        except (ValidationError, ValueError):
            log.warning("model_schema_miss", stage=stage, model=entry.model)
            return None
        usage = Usage(result.tokens_in, result.tokens_out)
        return Completion(
            result.text, parsed, usage, cost, entry.provider, entry.model, served_by=result.served_by
        )

    def stats(self, since: int = 0) -> CallStats:
        """The call records after the first `since` (none unless the gateway records calls): a snapshot."""
        return CallStats(tuple((self._calls or [])[since:]))

    def call_count(self) -> int:
        """How many call records the gateway holds: a `since` for a later `stats`."""
        return len(self._calls or ())

    def _record(
        self,
        stage: StageName,
        entry: Entry,
        call: str,
        outcome: Outcome | Callable[[], Outcome],
        tokens_out: int,
        started: float,
    ) -> None:
        """Records a request, when the gateway records calls; an `outcome` callable is called only then."""
        if self._calls is not None:
            found = outcome() if callable(outcome) else outcome
            seconds = time.perf_counter() - started
            self._calls.append(CallRecord(entry_id(stage, entry), call, found, tokens_out, seconds))

    def _failed(
        self,
        stage: StageName,
        exc: BaseException,
        *,
        entry: Entry | None = None,
        call: str = "",
        started: float = 0.0,
    ) -> None:
        """Logs a failed call and, given its `entry`, `call` and start (`time.perf_counter`), records it; an
        entry the Router refused as cooling down was never asked, so that isn't a request. The log line names
        the call, the entry and the provider's error code when it has them (LLD "Logs", F05-T10)."""
        if isinstance(exc, ContextTooLongError):
            log.error("context_too_long", stage=stage)
        else:
            found = {
                "call": call or None,
                "provider": entry.provider if entry is not None else None,
                "model": entry.model if entry is not None else None,
                "code": exc.code if isinstance(exc, ProviderError) else None,
            }
            fields = {name: value for name, value in found.items() if value is not None}
            log.warning("model_call_failed", stage=stage, error=_failure_label(exc), **fields)
        if self._calls is not None and entry is not None and not isinstance(exc, CoolingDownError):
            self._record(stage, entry, call, _failure_kind(exc), 0, started)

    def _time_for(self, stage: StageName, deadline_at: float) -> float:
        """The call's own timeout: `TIMEOUT_<STAGE>` when it ends before the deadline; otherwise past the
        deadline by `DEADLINE_MARGIN_S`, so the deadline's guard ends the call (see `DEADLINE_MARGIN_S`)."""
        left = deadline_at - asyncio.get_running_loop().time()
        stage_timeout = self._timeouts[stage]
        return stage_timeout if stage_timeout <= left else left + DEADLINE_MARGIN_S

    def _out_of_time(self, deadline_at: float) -> bool:
        return deadline_at - asyncio.get_running_loop().time() <= 0

    async def _note_cooldowns(self) -> None:
        """Refresh the cooldowns and write the ones that started or ended since the last look (LLD "6.6
        Circuit breaker"). A cooldown that ended and started again in between counts as both, and so does one
        renewed for another cause; one renewed for the same cause before it ended is the same cooldown."""
        try:
            now = await self.models.cooldowns()
        except Exception as exc:  # a bookkeeping failure never fails a question
            log.warning("cooldowns_unreadable", error=type(exc).__name__)
            return
        restarted = {
            name
            for name, old in self._cooling.items()
            if name in now
            and (now[name].started_at >= old.started_at + old.length_s or now[name].status != old.status)
        }
        for name in self._cooling:
            if name not in now or name in restarted:
                self.event_log.write("info", "gateway", "cooldown_ended", {"entry": name})
        for name, cooldown in now.items():
            if name not in self._cooling or name in restarted:
                fields = {"entry": name, "status": cooldown.status, "seconds": cooldown.length_s}
                self.event_log.write("warning", "gateway", "cooldown_started", fields)
        if now != self._cooling:
            self.cooldowns_changed.set()
        self._cooling = now

    # -- the paid entry's budget --------------------------------------------------------------------------

    async def _reserve(
        self, stage: StageName, entry: Entry, chars: int, spend: RequestSpend
    ) -> _Reservation | None:
        """Reserve the paid entry's estimate against the request and the day; None skips the entry."""
        assert entry.price is not None  # the config requires a price on a paid entry
        prompt_tokens = estimate_tokens(chars)
        max_tokens = self.config.stage(stage).max_tokens
        estimate = (
            prompt_tokens * entry.price.input_per_mtok + max_tokens * entry.price.output_per_mtok
        ) / 1e6
        if not spend.fits(estimate):
            log.info("model_entry_skipped", stage=stage, model=entry.model, why="request_cap")
            return None
        day = self.clock().date()
        # Shielded: a caller that leaves mid-reserve must not leave a committed reservation nobody settles.
        reserving = asyncio.ensure_future(self.budget.reserve(day, estimate, self.limits.daily_budget_usd))
        try:
            reserved = await asyncio.shield(reserving)
        except asyncio.CancelledError:
            self._background.spawn(self._release_if_reserved(reserving, day, estimate))
            raise
        except StoreUnavailableError as exc:  # no reservation, no paid call
            log.error("budget_reserve_failed", error=str(exc))
            return None
        if not reserved:
            log.info("model_entry_skipped", stage=stage, model=entry.model, why="budget")
            return None
        spend.spent += estimate
        return _Reservation(stage, entry, estimate, day, spend)

    async def _settle_success(self, reservation: _Reservation, result: ChatResult) -> float:
        """Settle a paid answer: the cost the provider reported, else its usage at the configured price, else
        the estimate (billed, but no usage the provider counted came)."""
        price = reservation.entry.price
        assert price is not None
        if result.cost_usd is not None:
            cost = result.cost_usd
        elif not result.billable_counts or result.tokens_in + result.tokens_out == 0:
            cost = reservation.estimate
        else:
            cost = (result.tokens_in * price.input_per_mtok + result.tokens_out * price.output_per_mtok) / 1e6
        ceiling = MAX_COST_OVER_ESTIMATE * reservation.estimate
        if cost > ceiling:
            log.warning("implausible_cost", stage=reservation.stage, cost=cost, estimate=reservation.estimate)
            cost = ceiling
        await self._settle(reservation, cost)
        return cost

    async def _settle_failure(self, reservation: _Reservation, exc: BaseException) -> None:
        """A call the provider refused settles at 0 (LLD "6.2 Daily budget"). One that may have run on the
        provider's side (a timeout, a 5xx, the visitor leaving mid-call) keeps its estimate: refunding it
        would let a visitor who disconnects spend past the cap unseen."""
        cost = 0.0 if isinstance(exc, ProviderError) and exc.refused else reservation.estimate
        if isinstance(exc, asyncio.CancelledError | GeneratorExit):
            # The caller is leaving: don't hold it on the database.
            self._background.spawn(self._settle(reservation, cost))
        else:
            await self._settle(reservation, cost)

    async def _release_if_reserved(
        self, reserving: "asyncio.Future[bool]", day: date, estimate: float
    ) -> None:
        """A reservation its caller left before it answered: give the estimate back if it was taken."""
        try:
            # Shielded: a shutdown cancelling this must not cut the reserve's commit.
            if await asyncio.shield(reserving):
                await self._settle_row(day, -estimate)
        except StoreUnavailableError:
            return
        except asyncio.CancelledError:
            # Shutdown ran out of time: the day's row may keep this estimate. Said, so the gap is explained.
            event = (
                "reservation_outcome_unknown" if reserving.cancelled() else "reservation_release_abandoned"
            )
            log.warning(event, day=str(day), estimate=estimate)
            reserving.add_done_callback(lambda f: f.cancelled() or f.exception())
            raise

    async def _settle(self, reservation: _Reservation, actual: float) -> None:
        reservation.spend.spent += actual - reservation.estimate
        await self._settle_row(reservation.day, actual - reservation.estimate)

    async def _settle_row(self, day: date, delta: float) -> None:
        lim = self.limits
        try:
            await self.budget.settle(
                day, delta, lim.budget_paid_cutoff * lim.daily_budget_usd, lim.daily_budget_usd, self.clock()
            )
        except StoreUnavailableError as exc:
            log.error("budget_settle_failed", error=str(exc))


async def wait_out_cooldown(
    gateway: ModelGateway, entry: str, max_wait_s: float, *, status: str | None = None
) -> bool:
    """Waits out `entry`'s cooldown (an entry id), as the gateway last read it, when it ends within
    `max_wait_s`; True at once when none is active, False without waiting when it ends later (a day's quota).
    With `status` (`RATE_LIMITED`), only a cooldown of that status is waited out, and without one it is False
    at once: there is nothing to wait for. For a caller that isn't latency-bound (the probe, the eval judge)
    and asks the entry again after it."""
    cooling = [c for c in gateway.cooldowns() if c.entry == entry and status in (None, c.status)]
    until = max((c.until for c in cooling), default=None)
    if until is None:
        return status is None
    wait_s = (until - gateway.clock()).total_seconds()
    if wait_s > max_wait_s:
        return False
    if wait_s + COOLDOWN_MARGIN_S > 0:
        await asyncio.sleep(wait_s + COOLDOWN_MARGIN_S)
    return True


def estimate_tokens(chars: int) -> int:
    """Tokens in `chars` characters of text, rounded up, without a tokenizer."""
    return math.ceil(chars / CHARS_PER_TOKEN)


async def _aclose(chunks: AsyncIterator[object]) -> None:
    if isinstance(chunks, AsyncGenerator):
        with contextlib.suppress(Exception):
            await chunks.aclose()


def _prompt_chars(messages: list[dict[str, str]]) -> int:
    return sum(len(m.get("content", "")) for m in messages)


def _rerank_chars(query: str, documents: list[str]) -> int:
    """The text a reranker reads and bills: the query once per document, plus the documents."""
    return len(query) * len(documents) + sum(len(d) for d in documents)
