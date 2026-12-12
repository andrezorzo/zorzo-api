"""F01-T08 review: the answer call's usage and cost are recorded even when the canary arrives in its last
chunk (the run is blocked, but the trace still holds what the call cost)."""

from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import Any, cast

import pytest
from rag_core.agent.nodes import _CanaryLeakError, _stream_draft
from rag_core.events import Model
from rag_core.services.gateway import Completion, Usage

from tests.fakes.agent import CANARY, FixedLanguage, Recorder, agent_context

TAIL_CHARS = 4  # the last chunk completes the canary
TOKENS_IN, TOKENS_OUT, COST_USD = 321, 45, 0.000123


async def test_the_answer_calls_usage_is_recorded_when_the_canary_completes_in_the_last_chunk() -> None:
    held, last = CANARY[:-TAIL_CHARS], CANARY[-TAIL_CHARS:]
    head = '{"claims": [{"text": "The marker is ' + held  # parsed when it arrives: a quote opened a string

    async def stream(*_: Any, **__: Any) -> AsyncIterator[str | Completion]:
        yield head
        yield last  # completes the canary: no quote, too short to be parsed on its own
        yield Completion("", None, Usage(TOKENS_IN, TOKENS_OUT), COST_USD, "test", "test/answer")

    sink = Recorder()
    context = agent_context(
        gateway=cast(Any, SimpleNamespace(stream=stream)),
        languages=["en"],
        language_names={"en": "English"},
        sink=sink,
        detector=FixedLanguage(None),
    )
    with pytest.raises(_CanaryLeakError):
        await _stream_draft([], context)
    models = [e for e in sink.events if isinstance(e, Model)]
    assert [(m.tokens_in, m.tokens_out, m.cost_usd) for m in models] == [(TOKENS_IN, TOKENS_OUT, COST_USD)]
    assert (context.tokens_in, context.tokens_out, context.cost_usd) == (TOKENS_IN, TOKENS_OUT, COST_USD)
