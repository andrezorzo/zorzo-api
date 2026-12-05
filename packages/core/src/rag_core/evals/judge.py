"""The eval judge (LLD "6.12 Eval run"): one schema-bound call per case and judgment, each with its prompt.

- faithfulness: each published claim backed or not by the passages it cites;
- answer relevancy: each published claim addressing the question or not;
- context relevancy: each reranked passage relevant to the question or not;
- correctness: whether the published claims state a `facts` case's expected answer.

It runs through its own gateway, whose `judge` stage is the one pinned entry of the eval config. The text it
judges (questions, claims, passages) goes in the user message as JSON strings, so it stays data.
"""

import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from typing import Any, cast

from pydantic import BaseModel, ConfigDict

from rag_core.models_config import StageName
from rag_core.services.gateway import ModelGateway, ModelsUnavailableError, RequestSpend

# The judgments, each with its prompt `evals/prompts/<name>.md`, in the order the eval set version hashes.
FAITHFULNESS = "faithfulness"
ANSWER_RELEVANCY = "answer_relevancy"
CONTEXT_RELEVANCY = "context_relevancy"
CORRECTNESS = "correctness"
JUDGMENTS = (FAITHFULNESS, ANSWER_RELEVANCY, CONTEXT_RELEVANCY, CORRECTNESS)
JUDGE_STAGE: StageName = "judge"  # the judge gateway's one stage

_STRICT = ConfigDict(extra="forbid", frozen=True)


class ClaimCheck(BaseModel):
    model_config = _STRICT
    i: int
    backed: bool


class ClaimChecks(BaseModel):
    model_config = _STRICT
    checks: list[ClaimCheck]


class ClaimRelevance(BaseModel):
    model_config = _STRICT
    i: int
    relevant: bool


class ClaimRelevances(BaseModel):
    model_config = _STRICT
    labels: list[ClaimRelevance]


class PassageRelevance(BaseModel):
    model_config = _STRICT
    i: int
    relevant: bool


class PassageRelevances(BaseModel):
    model_config = _STRICT
    labels: list[PassageRelevance]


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


async def _ask[S: BaseModel](
    gateway: ModelGateway,
    judgment: str,
    prompt: str,
    payload: dict[str, Any],
    schema: type[S],
    *,
    deadline_at: float,
    spend: RequestSpend,
    usage: JudgeUsage,
) -> S:
    """One judge call, counted under its judgment. Raises `JudgeError` when the judge fails or its reply
    doesn't validate (the gateway's schema miss)."""
    counted = usage.prompts[judgment]
    counted.calls += 1
    user = json.dumps(payload, ensure_ascii=False)
    messages = [{"role": "system", "content": prompt}, {"role": "user", "content": user}]
    try:
        completion = await gateway.complete(
            JUDGE_STAGE, messages, schema=schema, deadline_at=deadline_at, spend=spend
        )
    except ModelsUnavailableError as exc:
        counted.failures += 1
        raise JudgeError(f"{_label(judgment)}: the eval judge did not answer") from exc
    counted.tokens_in += completion.usage.tokens_in
    counted.tokens_out += completion.usage.tokens_out
    return cast(S, completion.parsed)


def _label(judgment: str) -> str:
    return judgment.replace("_", " ")


def _in_order(judgment: str, labels: Sequence[tuple[int, bool]], count: int, usage: JudgeUsage) -> list[bool]:
    """The labels by item number, in the items' order. Raises `JudgeError` unless every item is labelled
    once."""
    verdicts = dict(labels)
    if len(labels) != count or sorted(verdicts) != list(range(count)):
        usage.prompts[judgment].failures += 1
        raise JudgeError(f"{_label(judgment)}: the eval judge did not label every item once")
    return [verdicts[i] for i in range(count)]


async def judge_claims(
    gateway: ModelGateway,
    prompt: str,
    claims: Sequence[JudgedClaim],
    *,
    deadline_at: float,
    spend: RequestSpend,
    usage: JudgeUsage,
) -> list[bool]:
    """Whether each claim is backed by its cited passages, in the claims' order. Raises `JudgeError` when the
    judge fails or doesn't label every claim once."""
    payload = {
        "claims": [
            {"i": i, "claim": claim.text, "cited_passages": list(claim.passages)}
            for i, claim in enumerate(claims)
        ]
    }
    parsed = await _ask(
        gateway, FAITHFULNESS, prompt, payload, ClaimChecks, deadline_at=deadline_at, spend=spend, usage=usage
    )
    return _in_order(FAITHFULNESS, [(c.i, c.backed) for c in parsed.checks], len(claims), usage)


async def judge_answer_relevancy(
    gateway: ModelGateway,
    prompt: str,
    question: str,
    earlier: Sequence[str],
    claims: Sequence[str],
    *,
    deadline_at: float,
    spend: RequestSpend,
    usage: JudgeUsage,
) -> list[bool]:
    """Whether each published claim addresses the question (read with the conversation's `earlier`
    questions), in the claims' order. Raises `JudgeError` when the judge fails or doesn't label every claim
    once."""
    payload = {
        "earlier_questions": list(earlier),
        "question": question,
        "claims": [{"i": i, "claim": text} for i, text in enumerate(claims)],
    }
    parsed = await _ask(
        gateway,
        ANSWER_RELEVANCY,
        prompt,
        payload,
        ClaimRelevances,
        deadline_at=deadline_at,
        spend=spend,
        usage=usage,
    )
    return _in_order(ANSWER_RELEVANCY, [(c.i, c.relevant) for c in parsed.labels], len(claims), usage)


async def judge_context_relevancy(
    gateway: ModelGateway,
    prompt: str,
    question: str,
    passages: Sequence[str],
    *,
    deadline_at: float,
    spend: RequestSpend,
    usage: JudgeUsage,
) -> list[bool]:
    """Whether each reranked passage is relevant to the question, in the passages' order. Raises `JudgeError`
    when the judge fails or doesn't label every passage once."""
    payload = {
        "question": question,
        "passages": [{"i": i, "passage": text} for i, text in enumerate(passages)],
    }
    parsed = await _ask(
        gateway,
        CONTEXT_RELEVANCY,
        prompt,
        payload,
        PassageRelevances,
        deadline_at=deadline_at,
        spend=spend,
        usage=usage,
    )
    return _in_order(CONTEXT_RELEVANCY, [(p.i, p.relevant) for p in parsed.labels], len(passages), usage)


async def judge_correctness(
    gateway: ModelGateway,
    prompt: str,
    question: str,
    expected: str,
    claims: Sequence[str],
    *,
    deadline_at: float,
    spend: RequestSpend,
    usage: JudgeUsage,
) -> bool:
    """Whether the published claims state the expected answer (a paraphrase or translation counts). Raises
    `JudgeError` when the judge fails."""
    payload = {
        "question": question,
        "expected_answer": expected,
        "claims": [{"i": i, "claim": text} for i, text in enumerate(claims)],
    }
    parsed = await _ask(
        gateway, CORRECTNESS, prompt, payload, FactCheck, deadline_at=deadline_at, spend=spend, usage=usage
    )
    return parsed.stated
