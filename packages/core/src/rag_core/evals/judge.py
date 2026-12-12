"""The eval judge (LLD "6.12 Eval run"): one schema-bound call per case and judgment, each with its prompt.

- faithfulness: each published claim backed or not by the passages it cites;
- answer relevancy: each published claim addressing the question or not;
- context relevancy: each reranked passage relevant to the question or not;
- correctness: whether the published claims state a `facts` case's expected answer.

It runs through its own gateway, whose `judge` stage is the one pinned entry of the eval config. The text it
judges (questions, claims, passages) goes in the user message as JSON strings, so it stays data.
"""

import asyncio
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from typing import Any, Protocol, cast

from pydantic import BaseModel, ConfigDict

from rag_core.limits import Limits
from rag_core.models_config import StageName, pinned_entry_id
from rag_core.services.gateway import (
    RATE_LIMITED,
    ModelGateway,
    ModelsUnavailableError,
    RequestSpend,
    wait_out_cooldown,
)

# The judgments, each with its prompt `evals/prompts/<name>.md`, in the order the eval set version hashes.
FAITHFULNESS = "faithfulness"
ANSWER_RELEVANCY = "answer_relevancy"
CONTEXT_RELEVANCY = "context_relevancy"
CORRECTNESS = "correctness"
JUDGMENTS = (FAITHFULNESS, ANSWER_RELEVANCY, CONTEXT_RELEVANCY, CORRECTNESS)
JUDGE_STAGE: StageName = "judge"  # the judge gateway's one stage
# The judge isn't latency-bound: a call that failed with its entry cooling (a 429 cools the entry, and every
# call during the cooldown fails at once) is asked again, up to this many attempts in all, ...
JUDGE_ATTEMPTS = 3
# ... each after waiting out the entry's cooldown, up to this long; a longer one (a day's quota) ends them.
JUDGE_COOLDOWN_WAIT_MAX_S = 120

_STRICT = ConfigDict(extra="forbid", frozen=True)


class ClaimCheck(BaseModel):
    model_config = _STRICT
    i: int
    backed: bool


class ClaimChecks(BaseModel):
    model_config = _STRICT
    checks: list[ClaimCheck]


class Relevance(BaseModel):
    model_config = _STRICT
    i: int
    relevant: bool


class Relevances(BaseModel):
    """Answer relevancy's labels of the claims, or context relevancy's of the passages."""

    model_config = _STRICT
    labels: list[Relevance]


class FactCheck(BaseModel):
    model_config = _STRICT
    stated: bool


@dataclass(frozen=True)
class JudgedClaim:
    text: str  # as the visitor saw it
    passages: tuple[str, ...]  # the text of each passage it cites


class JudgeError(Exception):
    """The eval judge gave no usable verdict: the case is unscored, and the run fails. The message names the
    judgment, never the judged text."""


@dataclass
class PromptUsage:
    calls: int = 0
    failures: int = 0  # no reply, a reply that didn't validate, or an incomplete labelling
    tokens_in: int = 0
    tokens_out: int = 0


@dataclass
class JudgeUsage:
    """The eval judge's calls, failures and tokens per prompt, counted in memory for the run's summary; stored
    nowhere, and the verdict ignores them."""

    prompts: dict[str, PromptUsage] = field(default_factory=lambda: {j: PromptUsage() for j in JUDGMENTS})

    def summary(self) -> dict[str, dict[str, int]]:
        return {name: asdict(usage) for name, usage in self.prompts.items()}


def _label(judgment: str) -> str:
    return judgment.replace("_", " ")


def _in_order(judgment: str, labels: Sequence[tuple[int, bool]], count: int) -> list[bool]:
    """The labels by item number, in the items' order. Raises `JudgeError` unless every item is labelled
    once."""
    verdicts = dict(labels)
    if len(labels) != count or sorted(verdicts) != list(range(count)):
        raise JudgeError(f"{_label(judgment)}: the eval judge did not label every item once")
    return [verdicts[i] for i in range(count)]


def _items(key: str, texts: Sequence[str]) -> list[dict[str, Any]]:
    return [{"i": i, key: text} for i, text in enumerate(texts)]


class Judge(Protocol):
    """The eval judge's four judgments, as a run uses them; each raises `JudgeError`."""

    usage: JudgeUsage

    async def faithfulness(self, claims: Sequence[JudgedClaim]) -> list[bool]: ...

    async def answer_relevancy(
        self, question: str, earlier: Sequence[str], claims: Sequence[str]
    ) -> list[bool]: ...

    async def context_relevancy(self, question: str, passages: Sequence[str]) -> list[bool]: ...

    async def correctness(self, question: str, expected: str, claims: Sequence[str]) -> bool: ...


@dataclass
class EvalJudge:
    """The eval judge through its gateway, with each judgment's prompt. Each call gets its own deadline
    (`REQUEST_DEADLINE`) and spend (`REQUEST_COST_CAP_USD`), as a question does."""

    gateway: ModelGateway
    prompts: Mapping[str, str]  # by judgment
    limits: Limits
    usage: JudgeUsage = field(default_factory=JudgeUsage)

    async def faithfulness(self, claims: Sequence[JudgedClaim]) -> list[bool]:
        """Whether each claim is backed by its cited passages, in the claims' order."""
        payload = {
            "claims": [
                {"i": i, "claim": claim.text, "cited_passages": list(claim.passages)}
                for i, claim in enumerate(claims)
            ]
        }
        return await self._ask(
            FAITHFULNESS,
            payload,
            ClaimChecks,
            lambda parsed: _in_order(FAITHFULNESS, [(c.i, c.backed) for c in parsed.checks], len(claims)),
        )

    async def answer_relevancy(
        self, question: str, earlier: Sequence[str], claims: Sequence[str]
    ) -> list[bool]:
        """Whether each published claim addresses the question (read with the conversation's `earlier`
        questions), in the claims' order."""
        claimed = _items("claim", claims)
        payload = {"earlier_questions": list(earlier), "question": question, "claims": claimed}
        return await self._relevant(ANSWER_RELEVANCY, payload, len(claims))

    async def context_relevancy(self, question: str, passages: Sequence[str]) -> list[bool]:
        """Whether each reranked passage is relevant to the question, in the passages' order."""
        payload = {"question": question, "passages": _items("passage", passages)}
        return await self._relevant(CONTEXT_RELEVANCY, payload, len(passages))

    async def correctness(self, question: str, expected: str, claims: Sequence[str]) -> bool:
        """Whether the published claims state the expected answer (a paraphrase or translation counts)."""
        payload = {"question": question, "expected_answer": expected, "claims": _items("claim", claims)}
        return await self._ask(CORRECTNESS, payload, FactCheck, lambda parsed: parsed.stated)

    async def _relevant(self, judgment: str, payload: dict[str, Any], count: int) -> list[bool]:
        return await self._ask(
            judgment,
            payload,
            Relevances,
            lambda parsed: _in_order(judgment, [(r.i, r.relevant) for r in parsed.labels], count),
        )

    async def _ask[S: BaseModel, T](
        self, judgment: str, payload: dict[str, Any], schema: type[S], read: Callable[[S], T]
    ) -> T:
        """One judgment, counted once under its name, and its verdict read from the reply. A call that fails
        with the judge's entry cooling (a 429) is asked again, up to `JUDGE_ATTEMPTS` in all, each after
        waiting out the cooldown (`JUDGE_COOLDOWN_WAIT_MAX_S`), with a fresh deadline and the one spend.
        Raises `JudgeError` when the judge fails with no 429 cooldown on its entry, every attempt fails, or
        `read` finds the reply incomplete (never asked again)."""
        counted = self.usage.prompts[judgment]
        counted.calls += 1
        user = json.dumps(payload, ensure_ascii=False)
        messages = [
            {"role": "system", "content": self.prompts[judgment]},
            {"role": "user", "content": user},
        ]
        spend = RequestSpend(self.limits.request_cost_cap_usd)  # one cap over every attempt
        for attempt in range(JUDGE_ATTEMPTS):
            deadline_at = asyncio.get_running_loop().time() + self.limits.request_deadline
            try:
                completion = await self.gateway.complete(
                    JUDGE_STAGE, messages, schema=schema, deadline_at=deadline_at, spend=spend
                )
                break
            except ModelsUnavailableError as exc:
                # Only an entry cooling for a 429 is asked again: a reply that doesn't validate, a 5xx, a
                # timeout or a 401/404 cooldown fails the judgment at once (LLD 6.12 "Eval judge").
                entry = pinned_entry_id(self.gateway.config, JUDGE_STAGE)
                cooling = any(c.entry == entry and c.status == RATE_LIMITED for c in self.gateway.cooldowns())
                if (
                    attempt == JUDGE_ATTEMPTS - 1
                    or not cooling
                    or not await wait_out_cooldown(self.gateway, entry, JUDGE_COOLDOWN_WAIT_MAX_S)
                ):
                    counted.failures += 1
                    raise JudgeError(f"{_label(judgment)}: the eval judge did not answer") from exc
        counted.tokens_in += completion.usage.tokens_in
        counted.tokens_out += completion.usage.tokens_out
        try:
            return read(cast(S, completion.parsed))
        except JudgeError:
            counted.failures += 1
            raise
