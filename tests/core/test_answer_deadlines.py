"""F02-T30 AC1: the calls after the draft (repair, the contract fallback, the language retry) run to the
request's deadline less `VERIFY_RESERVE`, so the judge after them gets its time or the step makes no call (LLD
"6.3 Agent run", "Deadlines propagate")."""

import asyncio
from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import Any, cast
from uuid import uuid4

from pydantic import BaseModel
from rag_core.agent.context import AgentContext
from rag_core.agent.nodes import (
    ANSWER_CONTRACT_CALL,
    ANSWER_LANGUAGE_CALL,
    answer_step,
    repair_step,
    verify_step,
)
from rag_core.domain import Intent, load_prompts
from rag_core.events import StreamEvent
from rag_core.ports import SearchHit
from rag_core.services.gateway import STREAM_CALL, Completion, ModelGateway, RequestSpend, Usage
from rag_core.services.guard import CanaryWatch
from rag_core.services.redact import Redactor
from rag_core.services.route import RouteResult
from rag_core.services.verification import AnswerClaim, AnswerContract, CheckedClaim
from rag_core.tools import ToolRegistry

from tests.core.test_gateway import LIMITS, Rig, rig  # noqa: F401 (`rig` is a fixture)
from tests.fakes.openrouter import Reply

CANARY = "zorzo-canary-0123456789abcdefghijklmnop"
SECONDS_LEFT = 10  # the request's time left when the step starts: room for every call
INTENT = Intent(description="Any question.")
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
PASSAGE = SearchHit(1, "FAQ", "He builds data pipelines.", 1.0, authority=3)  # what ENGLISH's claim cites


class Recorder:
    def __init__(self) -> None:
        self.events: list[StreamEvent] = []

    def record(self, event: StreamEvent) -> None:
        self.events.append(event)


class FixedLanguage:
    """A detector that reads every text as one language."""

    def __init__(self, language: str) -> None:
        self.language = language

    def detect(self, text: str, min_score: float = 0.0) -> str | None:
        return self.language

    def ranked(self, text: str, k: int) -> list[tuple[str, float]]:
        return [(self.language, 1.0)]

    def warm(self) -> None:
        pass


class RecordingGateway:
    """A gateway that records each call's name and deadline: the stream sends `draft`, a schema-bound call
    answers `reply`."""

    def __init__(self, draft: str = "", reply: BaseModel | None = None) -> None:
        self.draft, self.reply = draft, reply
        self.deadlines: dict[str, float] = {}

    async def complete(
        self, stage: str, messages: Any, *, deadline_at: float, call: str, **_: Any
    ) -> Completion:
        self.deadlines[call] = deadline_at
        return Completion(
            self.reply.model_dump_json() if self.reply else "", self.reply, USAGE, 0.0, "t", "t/m"
        )

    async def stream(self, stage: str, messages: Any, *, deadline_at: float, **_: Any) -> AsyncIterator[Any]:
        self.deadlines[STREAM_CALL] = deadline_at
        yield self.draft
        yield Completion(self.draft, None, USAGE, 0.0, "t", "t/m")


def context(gateway: Any, seconds_left: float = SECONDS_LEFT, detector: Any = None) -> AgentContext:
    return AgentContext(
        gateway=cast(ModelGateway, gateway),
        embedder=cast(Any, None),
        store=cast(Any, None),
        rerankers=[],
        limits=LIMITS,
        prompts=load_prompts("zorzo", {"any": INTENT}),
        intents={"any": INTENT},
        languages=["en", "pt"],
        sink=Recorder(),
        corpus_version=1,
        deadline_at=asyncio.get_running_loop().time() + seconds_left,
        spend=RequestSpend(LIMITS.request_cost_cap_usd),
        classifier=cast(Any, None),
        defenses=cast(Any, None),
        suggestions=cast(Any, None),
        cache=cast(Any, None),
        canary=CanaryWatch(CANARY),
        trace_id=uuid4(),
        redactor=Redactor(),
        detector=detector or FixedLanguage("en"),
        tools=ToolRegistry([]),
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
    ctx = context(gateway, seconds_left=LIMITS.verify_reserve / 2)  # the request has time, the repair none
    update = await repair_step(cast(Any, repair_state()), runtime(ctx))
    assert update == {"outcome": "abstained"}
    assert fake.requests == []


async def test_a_contract_fallback_that_fails_with_time_left_is_the_models_failing() -> None:
    gateway = RecordingGateway(draft=NOT_THE_CONTRACT)  # the fallback gets no contract back
    ctx = context(gateway)
    update = await answer_step(cast(Any, answer_state()), runtime(ctx))
    assert update == {"degraded": "models_unavailable"}


async def test_a_contract_fallback_past_its_deadline_makes_no_call_and_ends_cut_by_the_deadline(
    rig: Rig,  # noqa: F811 (the fixture imported above)
) -> None:
    gateway, fake = rig.gateway, rig.fake
    ctx = context(gateway)

    def draft_until_only_the_judges_time_is_left(body: dict[str, Any]) -> Reply:
        # The draft takes the time: once it ends, the request has less than `VERIFY_RESERVE` left.
        ctx.deadline_at = asyncio.get_running_loop().time() + LIMITS.verify_reserve / 2
        return Reply(NOT_THE_CONTRACT)

    fake.respond(STREAM_MODEL, draft_until_only_the_judges_time_is_left)
    update = await answer_step(cast(Any, answer_state()), runtime(ctx))
    assert update == {"degraded": "deadline"}
    assert [request.body.get("stream") for request in fake.requests] == [True]  # the draft's request only


async def test_a_judge_cut_by_the_requests_deadline_abstains_after_the_draft(
    rig: Rig,  # noqa: F811 (the fixture imported above)
) -> None:
    gateway, fake = rig.gateway, rig.fake
    ctx = context(gateway)
    loop = asyncio.get_running_loop()

    def draft_until_little_time_is_left(body: dict[str, Any]) -> Reply:
        ctx.deadline_at = loop.time() + JUDGE_LEFT_S
        return Reply(ENGLISH.model_dump_json())

    fake.respond(STREAM_MODEL, draft_until_little_time_is_left)
    fake.always(JUDGE_MODEL, "hang")
    state: dict[str, Any] = {**answer_state(), "passages": [PASSAGE]}
    drafted = await answer_step(cast(Any, state), runtime(ctx))
    assert drafted == {"answer": ENGLISH} and ctx.drafted
    judge_started = loop.time()
    assert ctx.seconds_left() < LIMITS.timeout_judge  # min(TIMEOUT_JUDGE, time left) is the time left
    update = await verify_step(cast(Any, {**state, **drafted}), runtime(ctx))
    assert update == {"outcome": "abstained"}
    assert fake.models_called()[-1] == JUDGE_MODEL
    assert loop.time() < judge_started + LIMITS.timeout_judge  # the deadline cut the judge, not its timeout
