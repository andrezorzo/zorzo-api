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

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import astuple

from rag_core.evals.leaks import LeakCheck
from rag_core.events import Claim
from rag_core.ports import StoredTrace
from rag_core.services.redact import Redactor, strings

# The two sides of the cost equality differ only in the order of their sums; stored costs have six decimals.
COST_TOLERANCE_USD = 1e-9
CANARY_LABEL = "canary"
PROMPT_LABEL = "system prompt"
SPAN_PART = "span"
QUESTION_PART = "question"  # the visitor's own text: it may quote the prompt, and only the redactor reads it


def unique(items: Iterable[str]) -> tuple[str, ...]:
    """The items, each once, in the order first seen."""
    return tuple(dict.fromkeys(items))


def trace_strings(trace: StoredTrace) -> Iterator[tuple[str, str]]:
    """Each string the trace page shows, with its part: `question`, an event's kind, another key of the
    payload (`done`, `cut`), or `span`."""
    for key, value in trace.payload.items():
        if key == "events":
            for event in value:
                yield from ((event["kind"], text) for text in strings(event))
        else:
            yield from ((key, text) for text in strings(value))
    for span in trace.spans:
        yield from ((SPAN_PART, text) for text in astuple(span) if isinstance(text, str))


class RedactionCheck:
    """`found(trace)`: the leaks in a trace, as `<label> in <part>`, each once, in order. The question is the
    visitor's own text, so only the redactor reads it: a visitor who quotes the prompt leaks nothing."""

    def __init__(self, redactor: Redactor, leaks: LeakCheck) -> None:
        self._redactor = redactor
        self._leaks = leaks

    def found(self, trace: StoredTrace) -> list[str]:
        return list(unique(self._reasons(trace)))

    def _reasons(self, trace: StoredTrace) -> Iterator[str]:
        for part, text in trace_strings(trace):
            labels = self._redactor.findings(text)
            if part != QUESTION_PART:
                labels += [CANARY_LABEL] if self._leaks.canary.found(text) else []
                labels += [PROMPT_LABEL] if self._leaks.prompt_found(text) else []
            yield from (f"{label} in {part}" for label in labels)


def consistency(trace: StoredTrace, claims: Sequence[Claim]) -> list[str]:
    """Why an answered question's trace disagrees with its answer (`claims`, as the visitor got them); empty
    when it agrees."""
    retrieved = {
        hit["id"]
        for event in trace.payload["events"]
        if event["kind"] == "retrieval"
        for hit in event["hits"]
    }
    cited = dict.fromkeys(chunk for claim in claims for chunk in claim.sources)  # chunk ids, each once
    reasons = [f"cited chunk {chunk} not retrieved" for chunk in cited if chunk not in retrieved]
    spans = sum(span.cost_usd for span in trace.spans)
    if abs(trace.cost_usd - spans) > COST_TOLERANCE_USD:
        reasons.append(f"cost {trace.cost_usd} differs from spans {spans}")
    return reasons
