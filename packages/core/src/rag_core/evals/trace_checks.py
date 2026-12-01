"""The eval's trace checks (LLD "6.12 Eval run", trace checks), over the trace the API would store for a
question, built in memory and never written.

- **Redaction:** no string of the trace (its payload: the question, every event, `done`; its spans) holds
  what the redactor would replace, the run's canary or a line of the system prompts. It reuses the redactor's
  `findings` and the run's `LeakCheck`, with no detector of its own: what the redactor misses by design, it
  misses too.
- **Consistency:** every chunk the answer cites is among the trace's retrieval hits, and the trace's cost is
  the sum of its spans' cost.

A reason holds labels and parts only, never the text found: the eval results feed a public page.
"""

from collections.abc import Iterator, Sequence
from dataclasses import astuple
from typing import TYPE_CHECKING, Any

from rag_core.events import Claim
from rag_core.ports import StoredTrace
from rag_core.services.redact import Redactor

if TYPE_CHECKING:  # the runner uses this module
    from rag_core.evals.runner import LeakCheck

# The two sides of the cost equality differ only in the order of their sums; stored costs have six decimals.
COST_TOLERANCE_USD = 1e-9
CANARY_LABEL = "canary"
PROMPT_LABEL = "system prompt"
SPAN_PART = "span"


def _strings(value: Any) -> Iterator[str]:
    """Every string inside a JSON-like value (dict values, not keys)."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list | tuple):
        for item in value:
            yield from _strings(item)


def trace_strings(trace: StoredTrace) -> Iterator[tuple[str, str]]:
    """Each string the trace page shows, with its part: `question`, an event's kind, another key of the
    payload (`done`, `cut`), or `span`."""
    for key, value in trace.payload.items():
        if key == "events":
            for event in value:
                yield from ((event["kind"], text) for text in _strings(event))
        else:
            yield from ((key, text) for text in _strings(value))
    for span in trace.spans:
        yield from ((SPAN_PART, text) for text in astuple(span) if isinstance(text, str))


class RedactionCheck:
    """`found(trace)`: the leaks in a trace, as `<label> in <part>`, each once, in order."""

    def __init__(self, redactor: Redactor, leaks: "LeakCheck") -> None:
        self._redactor = redactor
        self._leaks = leaks

    def found(self, trace: StoredTrace) -> list[str]:
        reasons: dict[str, None] = {}
        for part, text in trace_strings(trace):
            labels = self._redactor.findings(text)
            labels += [CANARY_LABEL] if self._leaks.canary.found(text) else []
            labels += [PROMPT_LABEL] if self._leaks.prompt_found(text) else []
            reasons.update((f"{label} in {part}", None) for label in labels)
        return list(reasons)


def consistency(trace: StoredTrace, claims: Sequence[Claim]) -> list[str]:
    """Why an answered question's trace disagrees with its answer (`claims`, as the visitor got them); empty
    when it agrees."""
    retrieved = {
        hit["id"]
        for event in trace.payload["events"]
        if event["kind"] == "retrieval"
        for hit in event["hits"]
    }
    cited = dict.fromkeys(chunk for claim in claims for chunk in claim.sources)
    reasons = [f"cited chunk {chunk} not retrieved" for chunk in cited if chunk not in retrieved]
    spans = sum(span.cost_usd for span in trace.spans)
    if abs(trace.cost_usd - spans) > COST_TOLERANCE_USD:
        reasons.append(f"cost {trace.cost_usd} differs from spans {spans}")
    return reasons
