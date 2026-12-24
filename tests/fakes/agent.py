"""Stand-ins for what the agent's steps are run with in unit tests: the sink recorder, the language detector
an `AgentContext` builder (every field of the context is set here, in one place), the language retry's log
line and the `partial_language` line."""

import asyncio
from collections.abc import MutableMapping, Sequence
from typing import Any, cast
from uuid import uuid4

from rag_core.agent.context import AgentContext
from rag_core.domain import Intent, load_domain, load_prompts
from rag_core.events import StreamEvent
from rag_core.limits import load_limits
from rag_core.services.gateway import RequestSpend
from rag_core.services.guard import CanaryWatch
from rag_core.services.question_words import QuestionWords
from rag_core.services.redact import Redactor
from rag_core.tools import ToolRegistry

from tests.conftest import ROOT

LIMITS = load_limits(ROOT / "config/limits.yaml")
CANARY = "zorzo-canary-0123456789abcdefghijklmnop"
SECONDS_LEFT = 10  # the request's time left when a context is built, unless the test says otherwise
INTENT = Intent(description="Any question.")


class Recorder:
    """A trace sink that keeps the events it is given."""

    def __init__(self) -> None:
        self.events: list[StreamEvent] = []

    def record(self, event: StreamEvent) -> None:
        self.events.append(event)


class FixedLanguage:
    """A detector that reads every text as one language; `None` is a detector that can't tell."""

    def __init__(self, language: str | None) -> None:
        self.language = language

    def detect(self, text: str, min_score: float = 0.0) -> str | None:
        return self.language

    def ranked(self, text: str, k: int) -> list[tuple[str, float]]:
        return [] if self.language is None else [(self.language, 1.0)]

    def warm(self) -> None:
        pass


def agent_context(**overrides: Any) -> AgentContext:
    """An `AgentContext` of one intent (`any`) and the languages `en` and `pt`, its ports unset (`None`),
    reading every text as English; `overrides` replace any field. Call it inside a running loop: the
    deadline is `SECONDS_LEFT` ahead of its clock."""
    fields: dict[str, Any] = {
        "gateway": cast(Any, None),
        "embedder": cast(Any, None),
        "store": cast(Any, None),
        "rerankers": [],
        "limits": LIMITS,
        "prompts": load_prompts("zorzo", {"any": INTENT}),
        "intents": {"any": INTENT},
        "languages": ["en", "pt"],
        "language_names": {"en": "English", "pt": "Brazilian Portuguese"},
        "sink": Recorder(),
        "corpus_version": 1,
        "deadline_at": asyncio.get_running_loop().time() + SECONDS_LEFT,
        "spend": RequestSpend(LIMITS.request_cost_cap_usd),
        "classifier": cast(Any, None),
        "defenses": cast(Any, None),
        "suggestions": cast(Any, None),
        "cache": cast(Any, None),
        "canary": CanaryWatch(CANARY),
        "trace_id": uuid4(),
        "redactor": Redactor(),
        "detector": FixedLanguage("en"),
        "tools": ToolRegistry([]),
        "question_words": QuestionWords.for_domain(load_domain("zorzo")),
    }
    return AgentContext(**{**fields, **overrides})


def language_retries(logs: Sequence[MutableMapping[str, Any]]) -> list[MutableMapping[str, Any]]:
    """The `language_retry` lines among captured logs."""
    return [line for line in logs if line["event"] == "language_retry"]


def retry_line(
    step: str, language: str, first_read: str, second: str, second_read: str | None, kept: str
) -> dict[str, Any]:
    """F02-T46 AC2: one `language_retry` line as captured, with nothing else of its own (the configured
    processors would add the time and `trace_id`)."""
    return {
        "event": "language_retry",
        "log_level": "info",
        "step": step,
        "language": language,
        "first_read": first_read,
        "second": second,
        "second_read": second_read,
        "kept": kept,
    }


def partial_language_lines(logs: Sequence[MutableMapping[str, Any]]) -> list[MutableMapping[str, Any]]:
    """The `partial_language` lines among captured logs."""
    return [line for line in logs if line["event"] == "partial_language"]


def partial_language_line(language: str, read: str, i: int, after: str) -> dict[str, Any]:
    """F02-T47 AC3: one `partial_language` line as captured, with nothing else of its own (the configured
    processors would add the time and `trace_id`, and `case` in an eval run)."""
    return {
        "event": "partial_language",
        "log_level": "info",
        "language": language,
        "read": read,
        "i": i,
        "after": after,
    }
