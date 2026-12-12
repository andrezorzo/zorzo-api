"""Routing (LLD "6.3 Agent run"): one structured-output call classifies the question and rewrites it to stand
on its own, reading the conversation's earlier turns."""

import functools
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, cast

from pydantic import BaseModel, ConfigDict, create_model

from rag_core.limits import Limits
from rag_core.ports import LanguageDetector
from rag_core.services.conversation import Conversation, route_input
from rag_core.services.gateway import Completion, ModelGateway, RequestSpend
from rag_core.services.language import detected_language
from rag_core.services.redact import Redactor


class RouteResult(BaseModel):
    """The route output; `route_schema` narrows `intent` to the domain's intents (ADR 0011)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    intent: str
    standalone_question: str
    language: str  # ISO 639-1
    follow_up: bool  # the question refers to earlier turns (F01-T07)
    public_ok: bool  # whether the question may appear on public pages; never changes the answer


@dataclass(frozen=True)
class Routed:
    """`route`'s checked output, its model call, and the standalone question as the conversation keeps it
    (redacted)."""

    result: RouteResult
    completion: Completion
    remembered_question: str


@functools.cache
def route_schema(intents: tuple[str, ...]) -> type[RouteResult]:
    """The route output with `intent` limited to these names, so the model's structured output and the
    validation both know the domain's intents. Built once per set of names."""
    if not intents:
        raise ValueError("route needs at least one intent")
    intent: Any = Literal[intents]
    return create_model("RouteResult", __base__=RouteResult, intent=(intent, ...))


async def route(
    question: str,
    conversation: Conversation,
    *,
    limits: Limits,
    gateway: ModelGateway,
    prompt: str,
    schema: type[RouteResult],
    deadline_at: float,
    spend: RequestSpend,
    redactor: Redactor,
    detector: LanguageDetector,
    languages: Sequence[str],
) -> Routed:
    """The user message is the question with the conversation's history, as JSON (`route_input`). Raises
    `ModelsUnavailableError` when the `route` chain can't answer with the schema.

    The output is checked with what the core reads itself (LLD "6.3 Agent run", "Routing"): `public_ok` is
    false when the question holds personal data, and the question's detected language, when it is one of
    `languages` (the domain's), replaces the model's. The question is scanned once when the standalone
    question is the same text."""
    user = route_input(question, conversation, limits)
    completion = await gateway.complete(
        "route",
        [{"role": "system", "content": prompt}, {"role": "user", "content": user}],
        schema=schema,
        deadline_at=deadline_at,
        spend=spend,
    )
    result = cast(RouteResult, completion.parsed)
    detected = detected_language(detector, question, limits.language_detect_min)
    if result.standalone_question == question:
        scanned = redactor.scan(question)
        personal, remembered = scanned.personal_data, scanned.text
    else:
        personal, remembered = redactor.personal_data(question), redactor.text(result.standalone_question)
    checked = result.model_copy(
        update={
            "public_ok": result.public_ok and not personal,
            "language": detected if detected in languages else result.language,
        }
    )
    return Routed(checked, completion, remembered)
