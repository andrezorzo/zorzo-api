"""The eval judge waits out its entry's cooldown and asks again (F02-T15): a 429 cools the judge's one entry,
and a judge call during the cooldown would fail at once. Through a real gateway on a scripted router; the
waits are recorded, never slept."""

import asyncio
import time
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from rag_core.adapters.alerts import LogAlerter, LogAlertStore
from rag_core.adapters.event_log import LogEventLog
from rag_core.adapters.run_budget import RunBudget
from rag_core.evals.judge import (
    CORRECTNESS,
    JUDGE_ATTEMPTS,
    JUDGE_COOLDOWN_WAIT_MAX_S,
    JUDGMENTS,
    EvalJudge,
    JudgeError,
)
from rag_core.limits import load_limits
from rag_core.models_config import load_models
from rag_core.ports import ChatResult, Cooldown, ProviderError, RateLimitedError
from rag_core.services.alerts import Alerts
from rag_core.services.gateway import COOLDOWN_MARGIN_S, ModelGateway

ROOT = Path(__file__).resolve().parents[2]
LIMITS = load_limits(ROOT / "config/limits.yaml")
CONFIG = load_models(ROOT / "tests/fixtures/models.test.yaml")  # its judge stage has one free entry
JUDGE_ENTRY = "judge:openrouter/test/judge:free"
RETRY_AFTER_S = 60.0  # a 429's cooldown, within the judge's wait
DAY_QUOTA_S = 3600.0  # a cooldown past the judge's wait
RUN_BUDGET_USD = 1.0
STATED = '{"stated": true}'
SLEEP_SLACK_S = 1.0  # the test's own time between the 429 and the wait
WAIT_MIN_S = COOLDOWN_MARGIN_S  # a cooldown wait is longer than the margin; any shorter sleep is not one
REAL_SLEEP = asyncio.sleep  # before any test patches it


class ScriptedRouter:
    """Answers each judge call by its script, in order (then `STATED`): "429" answers 429 and cools the
    entry for `cooldown_s`, "500" fails without a cooldown, "401" fails and cools it for
    `cooldown_s`. `cooled_off` ends the cooldown, as time would."""

    def __init__(self, script: list[str], cooldown_s: float = RETRY_AFTER_S) -> None:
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
        step = self.script.pop(0) if self.script else STATED
        if step == "429":
            self._cooling[entry_id] = Cooldown("429", time.time(), self.cooldown_s)
            raise RateLimitedError()
        if step == "500":
            raise ProviderError("http 500")
        if step == "401":
            self._cooling[entry_id] = Cooldown("401", time.time(), self.cooldown_s)
            raise ProviderError("http 401")
        return ChatResult(step, 10, 5, entry_id=entry_id)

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


def _judge(router: ScriptedRouter, waits: "Waits") -> EvalJudge:
    """A judge on a real gateway over `router`; `waits` ends the router's cooldown with each wait."""
    waits.router = router
    alerts = Alerts(LogAlertStore(), LogAlerter(), LIMITS)
    budget = RunBudget(RUN_BUDGET_USD, "EVAL_RUN_BUDGET_USD")
    gateway = ModelGateway(CONFIG, router, budget, alerts, LogEventLog(), LIMITS)
    return EvalJudge(gateway, {j: f"judge {j}" for j in JUDGMENTS}, LIMITS)


class Waits:
    """Every cooldown wait (a sleep of more than the margin), recorded instead of slept; the router's
    cooldown ends with it. A shorter sleep is someone else's and goes to the real one."""

    def __init__(self) -> None:
        self.seconds: list[float] = []
        self.router: ScriptedRouter | None = None

    async def sleep(self, seconds: float, *_: Any) -> None:
        if seconds <= WAIT_MIN_S:
            await REAL_SLEEP(seconds)
            return
        self.seconds.append(seconds)
        if self.router is not None:
            self.router.cooled_off()


@pytest.fixture
def waits(monkeypatch: pytest.MonkeyPatch) -> Waits:
    recorded = Waits()
    monkeypatch.setattr(asyncio, "sleep", recorded.sleep)  # `wait_out_cooldown` calls `asyncio.sleep`
    return recorded


async def test_a_judge_call_that_gets_a_429_waits_out_the_cooldown_and_asks_again(waits: Waits) -> None:
    router = ScriptedRouter(["429"])
    judge = _judge(router, waits)
    assert await judge.correctness("Q?", "A.", ["A."]) is True
    assert router.calls == [JUDGE_ENTRY, JUDGE_ENTRY]
    assert len(waits.seconds) == 1
    longest = RETRY_AFTER_S + COOLDOWN_MARGIN_S
    assert longest - SLEEP_SLACK_S < waits.seconds[0] <= longest
    usage = judge.usage.prompts[CORRECTNESS]
    assert (usage.calls, usage.failures) == (1, 0)


async def test_a_judge_call_that_fails_every_attempt_fails_once(waits: Waits) -> None:
    router = ScriptedRouter(["429"] * JUDGE_ATTEMPTS)
    judge = _judge(router, waits)
    with pytest.raises(JudgeError, match="correctness: the eval judge did not answer"):
        await judge.correctness("Q?", "A.", ["A."])
    assert len(router.calls) == JUDGE_ATTEMPTS
    assert len(waits.seconds) == JUDGE_ATTEMPTS - 1
    usage = judge.usage.prompts[CORRECTNESS]
    assert (usage.calls, usage.failures) == (1, 1)


async def test_a_cooldown_past_the_wait_ends_the_attempts_at_once(waits: Waits) -> None:
    assert DAY_QUOTA_S > JUDGE_COOLDOWN_WAIT_MAX_S
    router = ScriptedRouter(["429"], cooldown_s=DAY_QUOTA_S)
    judge = _judge(router, waits)
    with pytest.raises(JudgeError):
        await judge.correctness("Q?", "A.", ["A."])
    assert router.calls == [JUDGE_ENTRY]
    assert waits.seconds == []
    assert judge.usage.prompts[CORRECTNESS].failures == 1


async def test_a_failure_with_no_cooldown_is_never_asked_again(waits: Waits) -> None:
    router = ScriptedRouter(["500"])
    judge = _judge(router, waits)
    with pytest.raises(JudgeError, match="did not answer"):
        await judge.correctness("Q?", "A.", ["A."])
    assert router.calls == [JUDGE_ENTRY]
    assert waits.seconds == []
    assert judge.usage.prompts[CORRECTNESS].failures == 1


async def test_a_cooldown_for_another_status_than_429_is_never_waited_out(waits: Waits) -> None:
    router = ScriptedRouter(["401"])
    judge = _judge(router, waits)
    with pytest.raises(JudgeError, match="did not answer"):
        await judge.correctness("Q?", "A.", ["A."])
    assert router.calls == [JUDGE_ENTRY]
    assert waits.seconds == []
    assert judge.usage.prompts[CORRECTNESS].failures == 1


async def test_an_incomplete_labelling_is_never_asked_again(waits: Waits) -> None:
    one_label = '{"labels": [{"i": 0, "relevant": true}]}'  # for two passages
    router = ScriptedRouter([one_label])
    judge = _judge(router, waits)
    with pytest.raises(JudgeError, match="did not label every item once"):
        await judge.context_relevancy("Q?", ["p0", "p1"])
    assert router.calls == [JUDGE_ENTRY]
    assert judge.usage.prompts["context_relevancy"].failures == 1


async def test_a_reply_that_isnt_the_judgments_json_fails_it_after_the_gateways_one_retry_and_no_wait(
    waits: Waits,
) -> None:
    router = ScriptedRouter(["Every claim looks fine."] * 2)  # a schema miss, asked again once by the gateway
    judge = _judge(router, waits)
    with pytest.raises(JudgeError, match="did not answer"):
        await judge.correctness("Q?", "A.", ["A."])
    assert router.calls == [JUDGE_ENTRY, JUDGE_ENTRY]  # no third ask: the judge doesn't ask again
    assert waits.seconds == []
    assert judge.usage.prompts[CORRECTNESS].failures == 1


async def test_a_429_waited_out_then_a_401_cooldown_ends_the_attempts(waits: Waits) -> None:
    router = ScriptedRouter(["429", "401"])
    judge = _judge(router, waits)
    with pytest.raises(JudgeError, match="did not answer"):
        await judge.correctness("Q?", "A.", ["A."])
    assert router.calls == [JUDGE_ENTRY, JUDGE_ENTRY]
    assert len(waits.seconds) == 1  # the 429's; the 401's cooldown is never waited out
    assert judge.usage.prompts[CORRECTNESS].failures == 1
