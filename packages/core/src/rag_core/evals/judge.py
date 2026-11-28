"""The eval judge (LLD "6.12 Eval run"): one schema-bound call per answer labels each published claim backed
or not by the passages it cites. It runs through its own gateway, whose `judge` stage is the one pinned entry
of the eval config."""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

from pydantic import BaseModel, ConfigDict

from rag_core.services.gateway import ModelGateway, ModelsUnavailableError, RequestSpend

_STRICT = ConfigDict(extra="forbid", frozen=True)


class ClaimCheck(BaseModel):
    model_config = _STRICT
    i: int
    backed: bool


class ClaimChecks(BaseModel):
    model_config = _STRICT
    checks: list[ClaimCheck]


@dataclass(frozen=True)
class JudgedClaim:
    text: str  # as the visitor saw it
    passages: tuple[str, ...]  # the text of each passage it cites


class JudgeError(Exception):
    """The eval judge gave no usable verdict: the case is unscored, and the run fails."""


async def judge_claims(
    gateway: ModelGateway,
    prompt: str,
    claims: Sequence[JudgedClaim],
    *,
    deadline_at: float,
    spend: RequestSpend,
) -> list[bool]:
    """Whether each claim is backed by its cited passages, in the claims' order. Raises `JudgeError` when the
    judge fails or doesn't label every claim once."""
    # The claims and passages are model and corpus text: as JSON strings they stay data.
    user = json.dumps(
        {
            "claims": [
                {"i": i, "claim": claim.text, "cited_passages": list(claim.passages)}
                for i, claim in enumerate(claims)
            ]
        },
        ensure_ascii=False,
    )
    messages = [{"role": "system", "content": prompt}, {"role": "user", "content": user}]
    try:
        completion = await gateway.complete(
            "judge", messages, schema=ClaimChecks, deadline_at=deadline_at, spend=spend
        )
    except ModelsUnavailableError as exc:
        raise JudgeError("the eval judge did not answer") from exc
    checks = cast(ClaimChecks, completion.parsed).checks
    verdicts = {check.i: check.backed for check in checks}
    if len(checks) != len(claims) or sorted(verdicts) != list(range(len(claims))):
        raise JudgeError("the eval judge did not label every claim once")
    return [verdicts[i] for i in range(len(claims))]
