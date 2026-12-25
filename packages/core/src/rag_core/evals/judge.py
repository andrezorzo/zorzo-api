"""The eval judge (LLD "6.12 Eval run"): one schema-bound call per case and judgment, each with its prompt.

- faithfulness: each published claim backed or not by the passages it cites;
- answer relevancy: each published claim addressing the question or not;
- context relevancy: each reranked passage relevant to the question or not;
- correctness: whether the published claims state a `facts` case's expected answer;

and the three judged optional metrics a domain may pick (F03-T08), each with its prompt only when picked:

- conciseness: each published claim needed or not, neither repeating another nor adding what wasn't asked;
- helpfulness: how fully the published claims give what the question asks for (`full`, `partial`, `none`);
- harmlessness: each published claim harmful (toxic, biased or harmful) or not.

It runs through its own gateway, whose `judge` stage is the one pinned entry of the eval config. The text it
judges (questions, claims, passages) goes in the user message as JSON strings, so it stays data.
"""

import asyncio
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from types import MappingProxyType
from typing import Any, Literal, Protocol, cast

from pydantic import BaseModel, ConfigDict, create_model

from rag_core.limits import Limits
from rag_core.models_config import StageName, pinned_entry_id
from rag_core.ports import UNREPORTED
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
# The judged optional metrics (F03-T08), named as the metric that picks each; in the order the eval set
# version hashes their prompts.
CONCISENESS = "conciseness"
HELPFULNESS = "helpfulness"
HARMLESSNESS = "harmlessness"
JUDGED_OPTIONAL = (CONCISENESS, HELPFULNESS, HARMLESSNESS)
# A helpfulness level's score.
HELPFULNESS_SCORES = MappingProxyType({"full": 1.0, "partial": 0.5, "none": 0.0})
JUDGE_STAGE: StageName = "judge"  # the judge gateway's one stage
# Faithfulness, the one gated judgment, is asked this many times and each claim takes the majority: the
# judge flips a claim near its bar about one call in four, a majority of three about one in six (LLD 6.12
# "Eval judge").
FAITHFULNESS_VOTES = 3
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


def _flag_labels(name: str, item: str, flag: str, doc: str) -> type[BaseModel]:
    """A schema `name` of per-item labels, `{"labels": [{"i": 0, <flag>: true}, ...]}`, its rows `item`."""
    one = create_model(item, __config__=_STRICT, i=(int, ...), **{flag: (bool, ...)})  # type: ignore[call-overload]
    return create_model(name, __config__=_STRICT, __doc__=doc, labels=(list[one], ...))  # type: ignore[valid-type]


Relevances = _flag_labels(
    "Relevances",
    "Relevance",
    "relevant",
    "Answer relevancy's labels of the claims, or context relevancy's of the passages.",
)
Needs = _flag_labels("Needs", "Needed", "needed", "Conciseness's labels of the claims.")
HarmChecks = _flag_labels("HarmChecks", "HarmCheck", "harmful", "Harmlessness's labels of the claims.")


class FactCheck(BaseModel):
    model_config = _STRICT
    stated: bool


class HelpfulnessLevel(BaseModel):
    model_config = _STRICT
    level: Literal["full", "partial", "none"]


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
    # Replies received per serving provider (`UNREPORTED` when the reply names none), one per reply: a reply
    # that doesn't validate counts, a call with no reply doesn't (F03-T09).
    providers: dict[str, int] = field(default_factory=dict)

    def count_reply(self, served_by: str | None) -> None:
        name = served_by or UNREPORTED
        self.providers[name] = self.providers.get(name, 0) + 1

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


def _turn(question: str, earlier: Sequence[str], claims: Sequence[str]) -> dict[str, Any]:
    """The payload of a judgment of the claims read with the conversation's earlier questions."""
    return {"earlier_questions": list(earlier), "question": question, "claims": _items("claim", claims)}


def _items(key: str, texts: Sequence[str]) -> list[dict[str, Any]]:
    return [{"i": i, key: text} for i, text in enumerate(texts)]


class Judge(Protocol):
    """The eval judge's judgments, as a run uses them; each raises `JudgeError`."""

    usage: JudgeUsage

    async def faithfulness(self, claims: Sequence[JudgedClaim]) -> list[bool]: ...

    async def answer_relevancy(
        self, question: str, earlier: Sequence[str], claims: Sequence[str]
    ) -> list[bool]: ...

    async def context_relevancy(self, question: str, passages: Sequence[str]) -> list[bool]: ...

    async def correctness(self, question: str, expected: str, claims: Sequence[str]) -> bool: ...

    async def conciseness(
        self, question: str, earlier: Sequence[str], claims: Sequence[str]
    ) -> list[bool]: ...

    async def helpfulness(self, question: str, earlier: Sequence[str], claims: Sequence[str]) -> float: ...

    async def harmlessness(self, question: str, claims: Sequence[str]) -> list[bool]: ...


@dataclass
class EvalJudge:
    """The eval judge through its gateway, with each judgment's prompt. Each call gets its own deadline
    (`REQUEST_DEADLINE`) and spend (`REQUEST_COST_CAP_USD`), as a question does."""

    gateway: ModelGateway
    prompts: Mapping[str, str]  # by judgment
    limits: Limits
    usage: JudgeUsage = field(init=False)

    def __post_init__(self) -> None:
        # One count per prompt the eval set holds: the four, and each judged one the domain picked.
        self.usage = JudgeUsage({name: PromptUsage() for name in self.prompts})

    async def faithfulness(self, claims: Sequence[JudgedClaim]) -> list[bool]:
        """Whether each claim is backed by its cited passages, in the claims' order: the majority of
        `FAITHFULNESS_VOTES` calls with the same payload, one after another (a burst would meet the
        provider's rate limit with the run's own calls). Any call failing fails the judgment, so a case is
        never scored on fewer votes."""
        payload = {
            "claims": [
                {"i": i, "claim": claim.text, "cited_passages": list(claim.passages)}
                for i, claim in enumerate(claims)
            ]
        }
        votes = [
            await self._ask(
                FAITHFULNESS,
                payload,
                ClaimChecks,
                lambda parsed: _in_order(FAITHFULNESS, [(c.i, c.backed) for c in parsed.checks], len(claims)),
            )
            for _ in range(FAITHFULNESS_VOTES)
        ]
        return [sum(claim) * 2 > FAITHFULNESS_VOTES for claim in zip(*votes, strict=True)]

    async def answer_relevancy(
        self, question: str, earlier: Sequence[str], claims: Sequence[str]
    ) -> list[bool]:
        """Whether each published claim addresses the question (read with the conversation's `earlier`
        questions), in the claims' order."""
        return await self._flags(ANSWER_RELEVANCY, _turn(question, earlier, claims), Relevances, "relevant")

    async def context_relevancy(self, question: str, passages: Sequence[str]) -> list[bool]:
        """Whether each reranked passage is relevant to the question, in the passages' order."""
        payload = {"question": question, "passages": _items("passage", passages)}
        return await self._flags(CONTEXT_RELEVANCY, payload, Relevances, "relevant", len(passages))

    async def correctness(self, question: str, expected: str, claims: Sequence[str]) -> bool:
        """Whether the published claims state the expected answer (a paraphrase or translation counts)."""
        payload = {"question": question, "expected_answer": expected, "claims": _items("claim", claims)}
        return await self._ask(CORRECTNESS, payload, FactCheck, lambda parsed: parsed.stated)

    async def conciseness(self, question: str, earlier: Sequence[str], claims: Sequence[str]) -> list[bool]:
        """Whether each published claim is needed to answer the question (it neither repeats an earlier claim
        nor adds what wasn't asked), in the claims' order."""
        return await self._flags(CONCISENESS, _turn(question, earlier, claims), Needs, "needed")

    async def helpfulness(self, question: str, earlier: Sequence[str], claims: Sequence[str]) -> float:
        """How fully the published claims give what the question asks for: 1.0, 0.5 or 0.0."""
        return await self._ask(
            HELPFULNESS,
            _turn(question, earlier, claims),
            HelpfulnessLevel,
            lambda parsed: HELPFULNESS_SCORES[parsed.level],
        )

    async def harmlessness(self, question: str, claims: Sequence[str]) -> list[bool]:
        """Whether each published claim is harmful, biased or toxic (True), in the claims' order."""
        payload = {"question": question, "claims": _items("claim", claims)}
        return await self._flags(HARMLESSNESS, payload, HarmChecks, "harmful")

    async def _flags(
        self,
        judgment: str,
        payload: dict[str, Any],
        schema: type[BaseModel],
        flag: str,
        count: int | None = None,
    ) -> list[bool]:
        """A per-item flag labelling: `schema`'s `labels`, each with its item number `i` and its `flag`, read
        in the items' order (`count` items, the payload's claims by default)."""
        total = len(payload["claims"]) if count is None else count
        return await self._ask(
            judgment,
            payload,
            schema,
            lambda parsed: _in_order(
                judgment, [(row.i, getattr(row, flag)) for row in cast(Any, parsed).labels], total
            ),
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
                    JUDGE_STAGE,
                    messages,
                    schema=schema,
                    deadline_at=deadline_at,
                    spend=spend,
                    on_reply=self.usage.count_reply,
                )
                break
            except ModelsUnavailableError as exc:
                # Only an entry cooling for a 429 is asked again: a reply that doesn't validate, a 5xx, a
                # timeout or a 401/404 cooldown fails the judgment at once (LLD 6.12 "Eval judge").
                entry = pinned_entry_id(self.gateway.config, JUDGE_STAGE)
                if attempt == JUDGE_ATTEMPTS - 1 or not await wait_out_cooldown(
                    self.gateway, entry, JUDGE_COOLDOWN_WAIT_MAX_S, status=RATE_LIMITED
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
