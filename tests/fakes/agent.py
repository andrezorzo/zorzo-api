"""Stand-ins for what the agent's steps are run with in unit tests: the sink recorder, the language detector
and an `AgentContext` builder (every field of the context is set here, in one place)."""

import asyncio
from typing import Any, cast
from uuid import uuid4

from rag_core.agent.context import AgentContext
from rag_core.domain import Intent, load_prompts
from rag_core.events import StreamEvent
from rag_core.limits import load_limits
from rag_core.services.gateway import RequestSpend
from rag_core.services.guard import CanaryWatch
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
    }
    return AgentContext(**{**fields, **overrides})
