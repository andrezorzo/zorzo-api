"""F02-T30 AC1: the calls after the draft (repair, the contract fallback, the language retry) run to the
request's deadline less `VERIFY_RESERVE`, so the judge after them gets its time or the step makes no call (LLD
"6.3 Agent run", "Deadlines propagate")."""

import asyncio
from collections.abc import AsyncIterator, Callable
from types import SimpleNamespace
from typing import Any, cast

import pytest
from pydantic import BaseModel
from rag_core.adapters.factory import build_run_gateway
from rag_core.adapters.run_budget import RunBudget
from rag_core.agent.context import AgentContext
from rag_core.agent.nodes import (
    ANSWER_CONTRACT_CALL,
    ANSWER_LANGUAGE_CALL,
    answer_step,
    repair_step,
    verify_step,
)
from rag_core.ports import SearchHit
from rag_core.services.gateway import (
    OK,
    STREAM_CALL,
    Completion,
    ModelGateway,
    ModelsUnavailableError,
    Usage,
)
from rag_core.services.route import RouteResult
from rag_core.services.verification import AnswerClaim, AnswerContract, CheckedClaim
from structlog.testing import capture_logs

from tests.conftest import served
from tests.core.test_gateway import CONFIG, Rig, rig  # noqa: F401 (`rig` is a fixture)
from tests.fakes.agent import LIMITS, SECONDS_LEFT, FixedLanguage, agent_context
from tests.fakes.openrouter import FakeOpenRouter, Reply

ROUTE = RouteResult(
    intent="any", standalone_question="Who is he?", language="en", follow_up=False, public_ok=True
)
ENGLISH = AnswerContract(
    answer_lang="en",
    claims=[AnswerClaim(text="He builds data pipelines.", sources=[1])],
    gap=None,
    abstained=False,
)
PORTUGUESE = AnswerContract(
    answer_lang="pt",
    claims=[AnswerClaim(text="Ele constrói pipelines.", sources=[1])],
    gap=None,
    abstained=False,
)
NOT_THE_CONTRACT = "He builds data pipelines."  # a draft that isn't the contract's JSON
USAGE = Usage(1, 1)
STREAM_MODEL = "test/answer-a:free"  # the answer chain's first entry, which gets the streamed draft
JUDGE_MODEL = "test/judge:free"
JUDGE_LEFT_S = 0.3  # the request's time left once the draft ends: well under TIMEOUT_JUDGE
JUDGE_CUT_MARGIN_S = 0.5  # how far past the request's deadline a judge cut by it may still be running
NO_TIME_FRACTION = 0.5  # of `VERIFY_RESERVE`: too little for a call that must leave verification its time
PASSAGE = SearchHit(1, "FAQ", "He builds data pipelines.", 1.0, authority=3)  # what ENGLISH's claim cites
RETRY_LEFT_S = 0.3  # the language retry's time once the draft ends: its deadline cuts the hanging call
RETRY_CUT_MARGIN_S = 0.5  # how far past its deadline a cut retry may still be running
# Every schema-bound call after the draft, in the order a run that needs them all makes them: the repair's
# language retry last (F02-T27 AC7).
CALLS_AFTER_THE_DRAFT = [ANSWER_CONTRACT_CALL, ANSWER_LANGUAGE_CALL, "repair", ANSWER_LANGUAGE_CALL]


class RecordingGateway:
    """A gateway that records each call's name and deadline: the stream sends `draft` (or fails before its
    first token, after running `before_failing`), a schema-bound call answers `reply`, and fails as an
    exhausted chain does when there is none."""

    def __init__(
        self,
        draft: str = "",
        reply: BaseModel | None = None,
        stream_fails: bool = False,
        before_failing: Callable[[], None] | None = None,
    ) -> None:
        self.draft, self.reply = draft, reply
        self.stream_fails, self.before_failing = stream_fails, before_failing
        self.deadlines: dict[str, float] = {}
        self.calls: list[tuple[str, float]] = []  # each schema-bound call's name and deadline, in order

    async def complete(
        self, stage: str, messages: Any, *, deadline_at: float, call: str, **_: Any
    ) -> Completion:
        self.deadlines[call] = deadline_at
        self.calls.append((call, deadline_at))
        if self.reply is None:
            raise ModelsUnavailableError
        return Completion(self.reply.model_dump_json(), self.reply, USAGE, 0.0, "t", "t/m")

    async def stream(self, stage: str, messages: Any, *, deadline_at: float, **_: Any) -> AsyncIterator[Any]:
        self.deadlines[STREAM_CALL] = deadline_at
        if self.stream_fails:
            if self.before_failing is not None:
                self.before_failing()
            raise ModelsUnavailableError
        yield self.draft
        yield Completion(self.draft, None, USAGE, 0.0, "t", "t/m")


def context(gateway: Any, seconds_left: float = SECONDS_LEFT, detector: Any = None) -> AgentContext:
    return agent_context(
        gateway=cast(ModelGateway, gateway),
        deadline_at=asyncio.get_running_loop().time() + seconds_left,
        detector=detector or FixedLanguage("en"),
    )


def runtime(ctx: AgentContext) -> Any:
    return SimpleNamespace(context=ctx)


def answer_state() -> dict[str, Any]:
    return {"route": ROUTE, "query": "Who is he?", "passages": []}


def repair_state() -> dict[str, Any]:
    claims = [CheckedClaim(text="He builds data pipelines.", sources=(1,), verdict="unsupported")]
    return {**answer_state(), "claims": claims}


def verification_time(ctx: AgentContext) -> float:
    return ctx.deadline_at - LIMITS.verify_reserve


async def test_repair_keeps_the_verifications_time() -> None:
    gateway = RecordingGateway(reply=ENGLISH)
    ctx = context(gateway)
    update = await repair_step(cast(Any, repair_state()), runtime(ctx))
    assert update["answer"] == ENGLISH
    assert gateway.deadlines == {"repair": verification_time(ctx)}


async def test_the_contract_fallback_keeps_the_verifications_time() -> None:
    gateway = RecordingGateway(draft=NOT_THE_CONTRACT, reply=ENGLISH)
    ctx = context(gateway)
    update = await answer_step(cast(Any, answer_state()), runtime(ctx))
    assert update["answer"] == ENGLISH
    # The streamed draft keeps the request's deadline (plan, "Decisions").
    assert gateway.deadlines == {STREAM_CALL: ctx.deadline_at, ANSWER_CONTRACT_CALL: verification_time(ctx)}


async def test_the_language_retry_keeps_the_verifications_time() -> None:
    gateway = RecordingGateway(draft=PORTUGUESE.model_dump_json(), reply=ENGLISH)
    ctx = context(gateway, detector=FixedLanguage("pt"))  # the first answer reads as Portuguese
    update = await answer_step(cast(Any, answer_state()), runtime(ctx))
    assert update["answer"] == ENGLISH
    assert gateway.deadlines == {STREAM_CALL: ctx.deadline_at, ANSWER_LANGUAGE_CALL: verification_time(ctx)}


async def test_a_repair_with_no_time_left_for_its_verification_makes_no_call_and_abstains(
    rig: Rig,  # noqa: F811 (the fixture imported above)
) -> None:
    gateway, fake = rig.gateway, rig.fake
    ctx = context(
        gateway, seconds_left=LIMITS.verify_reserve * NO_TIME_FRACTION
    )  # the request has time, the repair none
    update = await repair_step(cast(Any, repair_state()), runtime(ctx))
    assert update == {"outcome": "abstained"}
    assert fake.requests == []


async def test_a_contract_fallback_that_fails_with_time_left_is_the_models_failing() -> None:
    gateway = RecordingGateway(draft=NOT_THE_CONTRACT)  # the fallback gets no contract back
    ctx = context(gateway)
    update = await answer_step(cast(Any, answer_state()), runtime(ctx))
    assert update == {"degraded": "models_unavailable"}


def draft_takes_the_time(
    monkeypatch: pytest.MonkeyPatch, gateway: ModelGateway, ctx: AgentContext, left_s: float
) -> None:
    """As the gateway's stream ends, the request has `left_s` left. The deadline moves on the test's loop,
    not from the fake server's thread."""
    real_stream = gateway.stream

    async def stream(*args: Any, **kwargs: Any) -> AsyncIterator[Any]:
        async for item in real_stream(*args, **kwargs):
            if isinstance(item, Completion):  # the last item: the caller stops reading at it
                ctx.deadline_at = asyncio.get_running_loop().time() + left_s
            yield item

    monkeypatch.setattr(gateway, "stream", stream)


async def test_a_contract_fallback_past_its_deadline_makes_no_call_and_ends_cut_by_the_deadline(
    rig: Rig,  # noqa: F811 (the fixture imported above)
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gateway, fake = rig.gateway, rig.fake
    ctx = context(gateway)
    # The draft takes the time: once it ends, the request has less than `VERIFY_RESERVE` left.
    draft_takes_the_time(monkeypatch, gateway, ctx, LIMITS.verify_reserve * NO_TIME_FRACTION)
    fake.script(STREAM_MODEL, Reply(NOT_THE_CONTRACT))
    update = await answer_step(cast(Any, answer_state()), runtime(ctx))
    assert update == {"degraded": "deadline"}
    assert [request.body.get("stream") for request in fake.requests] == [True]  # the draft's request only


async def test_a_judge_cut_by_the_requests_deadline_abstains_after_the_draft(
    rig: Rig,  # noqa: F811 (the fixture imported above)
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gateway, fake = rig.gateway, rig.fake
    ctx = context(gateway)
    loop = asyncio.get_running_loop()
    draft_takes_the_time(monkeypatch, gateway, ctx, JUDGE_LEFT_S)
    fake.script(STREAM_MODEL, Reply(ENGLISH.model_dump_json()))
    fake.always(JUDGE_MODEL, "hang")
    state: dict[str, Any] = {**answer_state(), "passages": [PASSAGE]}
    drafted = await answer_step(cast(Any, state), runtime(ctx))
    assert drafted == {"answer": ENGLISH} and ctx.drafted
    update = await verify_step(cast(Any, {**state, **drafted}), runtime(ctx))
    assert update == {"outcome": "abstained"}
    assert fake.models_called()[-1] == JUDGE_MODEL
    # The deadline cut the judge: it ends within a margin of it, well before its own timeout.
    assert loop.time() < ctx.deadline_at + JUDGE_CUT_MARGIN_S


async def test_a_stream_failing_before_its_first_token_with_time_left_is_the_models_failing() -> None:
    gateway = RecordingGateway(stream_fails=True)
    ctx = context(gateway)
    update = await answer_step(cast(Any, answer_state()), runtime(ctx))
    assert update == {"degraded": "models_unavailable"}
    assert list(gateway.deadlines) == [STREAM_CALL]  # no fallback call


async def test_a_stream_failing_before_its_first_token_with_little_time_left_is_cut_by_the_deadline() -> None:
    ctx = context(None)

    def time_runs_out() -> None:
        ctx.deadline_at = asyncio.get_running_loop().time() + LIMITS.verify_reserve * NO_TIME_FRACTION

    gateway = RecordingGateway(stream_fails=True, before_failing=time_runs_out)
    ctx.gateway = cast(ModelGateway, gateway)
    update = await answer_step(cast(Any, answer_state()), runtime(ctx))
    assert update == {"degraded": "deadline"}


async def test_every_call_after_the_draft_keeps_the_verifications_time() -> None:
    # F02-T27 (F02-T30's nit): every schema-bound call after the draft passes `after_answer`, so a new one
    # that keeps `ctx.call`'s default (the request's deadline) fails here.
    gateway = RecordingGateway(draft=NOT_THE_CONTRACT, reply=PORTUGUESE)  # fallback, then language retry
    ctx = context(gateway, detector=FixedLanguage("pt"))
    drafted = await answer_step(cast(Any, answer_state()), runtime(ctx))
    assert drafted == {"answer": PORTUGUESE}
    await repair_step(cast(Any, repair_state()), runtime(ctx))
    assert [call for call, _ in gateway.calls] == CALLS_AFTER_THE_DRAFT
    assert {deadline for _, deadline in gateway.calls} == {verification_time(ctx)}


def run_gateway(fake: FakeOpenRouter) -> ModelGateway:
    """A gateway that records its calls (an eval run's), over the fake provider."""
    budget = RunBudget(0.0, "EVAL_RUN_BUDGET_USD")
    return build_run_gateway(served(CONFIG, fake), {"openrouter": "test-key"}, LIMITS, budget)


async def test_the_language_retry_is_recorded_as_its_own_call() -> None:
    # F02-T27 (F02-T17's nit): the retry's call record is `answer_language`, apart from the streamed draft.
    fake = FakeOpenRouter()
    fake.script(STREAM_MODEL, Reply(PORTUGUESE.model_dump_json()), Reply(ENGLISH.model_dump_json()))
    gateway = run_gateway(fake)
    try:
        ctx = context(gateway, detector=FixedLanguage("pt"))
        update = await answer_step(cast(Any, answer_state()), runtime(ctx))
    finally:
        await gateway.close()
    assert update["answer"] == ENGLISH
    calls = [(c.call, c.outcome) for c in gateway.stats().calls]
    assert calls == [(STREAM_CALL, OK), (ANSWER_LANGUAGE_CALL, OK)]


async def test_a_language_retry_cut_at_its_deadline_keeps_the_first_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # F02-T27 (F02-T17's nits): the retry hangs; `after_answer` cuts it, the first answer stands and a log
    # line says the check's retry didn't run.
    fake = FakeOpenRouter()
    fake.script(STREAM_MODEL, Reply(PORTUGUESE.model_dump_json()))
    fake.always(STREAM_MODEL, "hang")
    gateway = run_gateway(fake)
    loop = asyncio.get_running_loop()
    try:
        ctx = context(gateway, detector=FixedLanguage("pt"))
        draft_takes_the_time(monkeypatch, gateway, ctx, LIMITS.verify_reserve + RETRY_LEFT_S)
        with capture_logs() as logs:
            update = await answer_step(cast(Any, answer_state()), runtime(ctx))
        ended = loop.time()
    finally:
        await gateway.close()
    assert update == {"answer": PORTUGUESE}
    assert ended < verification_time(ctx) + RETRY_CUT_MARGIN_S  # cut at its deadline, not its timeout
    # F02-T46 AC2: the retry's one line says no second answer came.
    retries = [line for line in logs if line["event"] == "language_retry"]
    assert retries == [
        {
            "event": "language_retry",
            "log_level": "info",
            "step": "answer",
            "language": "en",
            "first_read": "pt",
            "second": "none",
            "second_read": None,
            "kept": "first",
        }
    ]


class FailsOnSecondRead:
    """A detector that reads the first text as Portuguese and fails on every one after it."""

    def __init__(self) -> None:
        self.reads = 0

    def detect(self, text: str, min_score: float = 0.0) -> str | None:
        self.reads += 1
        if self.reads > 1:
            raise RuntimeError("detector failed")
        return "pt"


async def test_a_detector_failing_on_the_second_answer_logs_no_reading() -> None:
    # F02-T46 AC2: the second answer is kept and verified; its reading is null, the failure its own warning.
    gateway = RecordingGateway(draft=PORTUGUESE.model_dump_json(), reply=ENGLISH)
    ctx = context(gateway, detector=FailsOnSecondRead())
    with capture_logs() as logs:
        update = await answer_step(cast(Any, answer_state()), runtime(ctx))
    assert update["answer"] == ENGLISH
    retries = [line for line in logs if line["event"] == "language_retry"]
    assert retries == [
        {
            "event": "language_retry",
            "log_level": "info",
            "step": "answer",
            "language": "en",
            "first_read": "pt",
            "second": "claims",
            "second_read": None,
            "kept": "second",
        }
    ]
    assert {"event": "language_detection_failed", "log_level": "warning", "error": "RuntimeError"} in logs
