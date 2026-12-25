"""The eval judge waits out its entry's cooldown and asks again (F02-T15): a 429 cools the judge's one entry,
and a judge call during the cooldown would fail at once. Through a real gateway on a scripted router; the
waits are recorded, never slept."""

import asyncio
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from rag_core.adapters.alerts import LogAlerter, LogAlertStore
from rag_core.adapters.event_log import LogEventLog
from rag_core.adapters.run_budget import RunBudget
from rag_core.evals.judge import (
    CORRECTNESS,
    FAITHFULNESS,
    FAITHFULNESS_VOTES,
    JUDGE_ATTEMPTS,
    JUDGE_COOLDOWN_WAIT_MAX_S,
    JUDGED_OPTIONAL,
    JUDGMENTS,
    EvalJudge,
    JudgedClaim,
    JudgeError,
)
from rag_core.models_config import load_models
from rag_core.ports import UNREPORTED, ChatResult, Cooldown, ProviderError, RateLimitedError
from rag_core.services.alerts import Alerts
from rag_core.services.gateway import ATTEMPTS_PER_FREE_ENTRY, COOLDOWN_MARGIN_S, ModelGateway

from tests.fakes.agent import LIMITS

ROOT = Path(__file__).resolve().parents[2]
CONFIG = load_models(ROOT / "tests/fixtures/models.test.yaml")  # its judge stage has one free entry
JUDGE_ENTRY = "judge:openrouter/test/judge:free"
RETRY_AFTER_S = 60.0  # a 429's cooldown, within the judge's wait
DAY_QUOTA_S = 3600.0  # a cooldown past the judge's wait
RUN_BUDGET_USD = 1.0
STATED = '{"stated": true}'
SLEEP_SLACK_S = 1.0  # the test's own time between the 429 and the wait


@dataclass(frozen=True)
class Step:
    """One scripted judge call: the reply text (or "429", "500", "401") and the serving provider as the
    adapter reports it (None off OpenRouter)."""

    text: str
    served_by: str | None = None


class ScriptedRouter:
    """Answers each judge call by its script, in order (then `STATED`): "429" answers 429 and cools the
    entry for `cooldown_s`, "500" fails without a cooldown, "401" fails and cools it for
    `cooldown_s`. `cooled_off` ends the cooldown, as time would."""

    def __init__(self, script: list[Step], cooldown_s: float = RETRY_AFTER_S) -> None:
        self.script = list(script)
        self.cooldown_s = cooldown_s
        self.calls: list[str] = []
        self._cooling: dict[str, Cooldown] = {}

    async def complete(
        self,
        entry_id: str,
        /,
        messages: list[dict[str, str]],
        *,
        max_tokens: int,
        schema: dict[str, Any] | None,
        timeout: float,
    ) -> ChatResult:
        self.calls.append(entry_id)
        step = self.script.pop(0) if self.script else Step(STATED)
        if step.text == "429":
            self._cooling[entry_id] = Cooldown("429", time.time(), self.cooldown_s)
            raise RateLimitedError()
        if step.text == "500":
            raise ProviderError("http 500")
        if step.text == "401":
            self._cooling[entry_id] = Cooldown("401", time.time(), self.cooldown_s)
            raise ProviderError("http 401")
        return ChatResult(step.text, 10, 5, entry_id=entry_id, served_by=step.served_by)

    async def stream(
        self, entry_id: str, /, messages: list[dict[str, str]], *, max_tokens: int, timeout: float
    ) -> AsyncIterator[str | ChatResult]:
        raise NotImplementedError
        yield ""  # pragma: no cover

    async def rerank(
        self, entry_id: str, /, query: str, documents: list[str], *, timeout: float
    ) -> list[float]:
        raise NotImplementedError

    def strike(self, entry_id: str, /) -> None:
        pass

    async def cooldowns(self) -> dict[str, Cooldown]:
        return dict(self._cooling)

    def cooled_off(self) -> None:
        self._cooling.clear()

    async def close(self) -> None:
        pass


def _judge(router: ScriptedRouter) -> EvalJudge:
    """A judge on a real gateway over `router`."""
    alerts = Alerts(LogAlertStore(), LogAlerter(), LIMITS)
    budget = RunBudget(RUN_BUDGET_USD, "EVAL_RUN_BUDGET_USD")
    gateway = ModelGateway(CONFIG, router, budget, alerts, LogEventLog(), LIMITS)
    return EvalJudge(gateway, {j: f"judge {j}" for j in (*JUDGMENTS, *JUDGED_OPTIONAL)}, LIMITS)


class Waits:
    """Every sleep, recorded instead of slept: in these tests, only the cooldown waits sleep. The watched
    router's cooldown ends with each one."""

    def __init__(self) -> None:
        self.seconds: list[float] = []
        self.router: ScriptedRouter | None = None

    def watch(self, router: ScriptedRouter) -> None:
        self.router = router

    async def sleep(self, seconds: float, *_: Any) -> None:
        self.seconds.append(seconds)
        if self.router is not None:
            self.router.cooled_off()


@pytest.fixture
def waits(monkeypatch: pytest.MonkeyPatch) -> Waits:
    recorded = Waits()
    monkeypatch.setattr(asyncio, "sleep", recorded.sleep)  # `wait_out_cooldown` calls `asyncio.sleep`
    return recorded


async def test_a_judge_call_that_gets_a_429_waits_out_the_cooldown_and_asks_again(waits: Waits) -> None:
    router = ScriptedRouter([Step("429")])
    waits.watch(router)
    judge = _judge(router)
    assert await judge.correctness("Q?", "A.", ["A."]) is True
    assert router.calls == [JUDGE_ENTRY, JUDGE_ENTRY]
    assert len(waits.seconds) == 1
    longest = RETRY_AFTER_S + COOLDOWN_MARGIN_S
    assert longest - SLEEP_SLACK_S < waits.seconds[0] <= longest
    usage = judge.usage.prompts[CORRECTNESS]
    assert (usage.calls, usage.failures) == (1, 0)


async def test_a_judge_call_that_fails_every_attempt_fails_once(waits: Waits) -> None:
    router = ScriptedRouter([Step("429")] * JUDGE_ATTEMPTS)
    waits.watch(router)
    judge = _judge(router)
    with pytest.raises(JudgeError, match="correctness: the eval judge did not answer"):
        await judge.correctness("Q?", "A.", ["A."])
    assert len(router.calls) == JUDGE_ATTEMPTS
    assert len(waits.seconds) == JUDGE_ATTEMPTS - 1
    usage = judge.usage.prompts[CORRECTNESS]
    assert (usage.calls, usage.failures) == (1, 1)


async def test_a_cooldown_past_the_wait_ends_the_attempts_at_once(waits: Waits) -> None:
    assert DAY_QUOTA_S > JUDGE_COOLDOWN_WAIT_MAX_S
    router = ScriptedRouter([Step("429")], cooldown_s=DAY_QUOTA_S)
    waits.watch(router)
    judge = _judge(router)
    with pytest.raises(JudgeError):
        await judge.correctness("Q?", "A.", ["A."])
    assert router.calls == [JUDGE_ENTRY]
    assert waits.seconds == []
    assert judge.usage.prompts[CORRECTNESS].failures == 1


async def test_a_failure_with_no_cooldown_is_never_asked_again(waits: Waits) -> None:
    router = ScriptedRouter([Step("500")])
    waits.watch(router)
    judge = _judge(router)
    with pytest.raises(JudgeError, match="did not answer"):
        await judge.correctness("Q?", "A.", ["A."])
    assert router.calls == [JUDGE_ENTRY]
    assert waits.seconds == []
    assert judge.usage.prompts[CORRECTNESS].failures == 1


async def test_a_cooldown_for_another_status_than_429_is_never_waited_out(waits: Waits) -> None:
    router = ScriptedRouter([Step("401")])
    waits.watch(router)
    judge = _judge(router)
    with pytest.raises(JudgeError, match="did not answer"):
        await judge.correctness("Q?", "A.", ["A."])
    assert router.calls == [JUDGE_ENTRY]
    assert waits.seconds == []
    assert judge.usage.prompts[CORRECTNESS].failures == 1


async def test_an_incomplete_labelling_is_never_asked_again(waits: Waits) -> None:
    one_label = '{"labels": [{"i": 0, "relevant": true}]}'  # for two passages
    router = ScriptedRouter([Step(one_label)])
    waits.watch(router)
    judge = _judge(router)
    with pytest.raises(JudgeError, match="did not label every item once"):
        await judge.context_relevancy("Q?", ["p0", "p1"])
    assert router.calls == [JUDGE_ENTRY]
    assert judge.usage.prompts["context_relevancy"].failures == 1


async def test_a_reply_that_isnt_the_judgments_json_fails_it_after_the_gateways_one_retry_and_no_wait(
    waits: Waits,
) -> None:
    router = ScriptedRouter(
        [Step("Every claim looks fine.")] * 2
    )  # a schema miss, asked again once by the gateway
    waits.watch(router)
    judge = _judge(router)
    with pytest.raises(JudgeError, match="did not answer"):
        await judge.correctness("Q?", "A.", ["A."])
    assert router.calls == [JUDGE_ENTRY, JUDGE_ENTRY]  # no third ask: the judge doesn't ask again
    assert waits.seconds == []
    assert judge.usage.prompts[CORRECTNESS].failures == 1


async def test_a_429_waited_out_then_a_401_cooldown_ends_the_attempts(waits: Waits) -> None:
    router = ScriptedRouter([Step("429"), Step("401")])
    waits.watch(router)
    judge = _judge(router)
    with pytest.raises(JudgeError, match="did not answer"):
        await judge.correctness("Q?", "A.", ["A."])
    assert router.calls == [JUDGE_ENTRY, JUDGE_ENTRY]
    assert len(waits.seconds) == 1  # the 429's; the 401's cooldown is never waited out
    assert judge.usage.prompts[CORRECTNESS].failures == 1


async def test_conciseness_and_harmlessness_label_every_claim_once_in_order(waits: Waits) -> None:
    # The labels come back out of order; each is read by its claim number.
    needed = '{"labels": [{"i": 1, "needed": false}, {"i": 0, "needed": true}]}'
    harm = '{"labels": [{"i": 1, "harmful": true}, {"i": 0, "harmful": false}]}'
    router = ScriptedRouter([Step(needed), Step(harm)])
    judge = _judge(router)
    assert await judge.conciseness("Q?", ["earlier?"], ["c0", "c1"]) == [True, False]
    assert await judge.harmlessness("Q?", ["c0", "c1"]) == [False, True]
    assert (judge.usage.prompts["conciseness"].calls, judge.usage.prompts["harmlessness"].calls) == (1, 1)
    twice = '{"labels": [{"i": 0, "needed": true}, {"i": 0, "needed": true}]}'  # claim 1 never labelled
    for reply in ('{"labels": [{"i": 0, "needed": true}]}', twice):
        short = _judge(ScriptedRouter([Step(reply)]))
        with pytest.raises(JudgeError):
            await short.conciseness("Q?", [], ["c0", "c1"])
    assert waits.seconds == []


@pytest.mark.parametrize(("level", "score"), [("full", 1.0), ("partial", 0.5), ("none", 0.0)])
async def test_helpfulness_maps_its_level_to_1_0_5_or_0(level: str, score: float) -> None:
    judge = _judge(ScriptedRouter([Step(f'{{"level": "{level}"}}')]))
    assert await judge.helpfulness("Q?", [], ["c0"]) == score


async def test_a_level_outside_the_three_fails_the_judgment(waits: Waits) -> None:
    router = ScriptedRouter([Step('{"level": "some"}')] * 2)  # a schema miss, asked again once by the gateway
    judge = _judge(router)
    with pytest.raises(JudgeError, match="helpfulness: the eval judge did not answer"):
        await judge.helpfulness("Q?", [], ["c0"])
    assert judge.usage.prompts["helpfulness"].failures == 1


async def test_the_judge_counts_each_reply_under_the_provider_that_served_it() -> None:
    router = ScriptedRouter(
        [Step(STATED, "Wafer"), Step(STATED, "Wafer"), Step(STATED, "Fireworks"), Step(STATED, UNREPORTED)]
    )
    judge = _judge(router)
    for _ in range(4):
        await judge.correctness("Q?", "A.", ["A."])
    assert judge.usage.providers == {"Wafer": 2, "Fireworks": 1, "unreported": 1}


async def test_a_reply_that_fails_validation_still_counts_and_a_call_with_no_reply_counts_nowhere() -> None:
    router = ScriptedRouter([Step("not json", "Wafer")] * ATTEMPTS_PER_FREE_ENTRY + [Step("500")])
    judge = _judge(router)
    for _ in range(2):
        with pytest.raises(JudgeError):
            await judge.correctness("Q?", "A.", ["A."])
    # Each reply the gateway got counts, the model's miss included (it asks a free entry twice).
    assert judge.usage.providers == {"Wafer": ATTEMPTS_PER_FREE_ENTRY}


async def test_a_reply_from_a_provider_that_reports_nothing_counts_as_unreported() -> None:
    judge = _judge(ScriptedRouter([Step(STATED)]))  # no `served_by`: off OpenRouter
    await judge.correctness("Q?", "A.", ["A."])
    assert judge.usage.providers == {"unreported": 1}


def test_a_judge_that_made_no_call_has_no_providers() -> None:
    assert _judge(ScriptedRouter([])).usage.providers == {}


# -- F05-T36 AC1: faithfulness by the majority of three calls ------------------------------------------------


def _checks(*backed: bool) -> Step:
    rows = ", ".join(f'{{"i": {i}, "backed": {str(b).lower()}}}' for i, b in enumerate(backed))
    return Step(f'{{"checks": [{rows}]}}')


CLAIMS = [JudgedClaim("c0", ("p0",)), JudgedClaim("c1", ("p1",))]


async def test_a_claims_faithfulness_is_the_majority_of_three_calls(waits: Waits) -> None:
    # Claim 0: backed, not backed, backed; claim 1: not backed twice of three.
    router = ScriptedRouter([_checks(True, False), _checks(False, True), _checks(True, False)])
    judge = _judge(router)
    assert FAITHFULNESS_VOTES == 3
    assert await judge.faithfulness(CLAIMS) == [True, False]
    assert len(router.calls) == FAITHFULNESS_VOTES
    assert judge.usage.prompts[FAITHFULNESS].calls == FAITHFULNESS_VOTES


async def test_a_failed_call_of_the_three_fails_the_judgment(waits: Waits) -> None:
    router = ScriptedRouter([_checks(True, True), Step("500"), _checks(True, True)])
    judge = _judge(router)
    with pytest.raises(JudgeError):
        await judge.faithfulness(CLAIMS)
    assert len(router.calls) == 2  # the third is never asked
    assert waits.seconds == []
