"""The eval's trace checks (LLD "6.12 Eval run", trace checks), over the trace the API would store for a
question, built in memory and never written.

- **Redaction:** no string of the trace (its payload: the question, every event, `done`; its spans) holds
  what the redactor would replace, the run's canary or a line of the system prompts. It reuses the redactor's
  `findings` and the run's `LeakCheck`, with no detector of its own: what the redactor misses by design, it
  misses too.
- **Consistency:** every chunk the answer cites is among the trace's retrieval hits or the chunks its `tool`
  events returned, every tool source it cites names a tool and argument whose `tool` call ended `ok`, and the
  trace's cost is the sum of its spans' cost.

A reason holds labels and parts only, never the text found: the eval results feed a public page.
"""

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import astuple
from typing import Any

from rag_core.evals.leaks import LeakCheck
from rag_core.events import Claim
from rag_core.ports import StoredTrace
from rag_core.services.redact import Redactor, strings

# The two sides of the cost equality differ only in the order of their sums; stored costs have six decimals.
COST_TOLERANCE_USD = 1e-9
CANARY_LABEL = "canary"
PROMPT_LABEL = "system prompt"
SPAN_PART = "span"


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
    """`found(trace)`: the leaks in a trace, as `<label> in <part>`, each once, in order."""

    def __init__(self, redactor: Redactor, leaks: LeakCheck) -> None:
        self._redactor = redactor
        self._leaks = leaks

    def found(self, trace: StoredTrace) -> list[str]:
        return list(unique(self._reasons(trace)))

    def _reasons(self, trace: StoredTrace) -> Iterator[str]:
        for part, text in trace_strings(trace):
            labels = self._redactor.findings(text)
            labels += [CANARY_LABEL] if self._leaks.canary.found(text) else []
            labels += [PROMPT_LABEL] if self._leaks.prompt_found(text) else []
            yield from (f"{label} in {part}" for label in labels)


def ok_calls(events: Iterable[Mapping[str, Any]]) -> frozenset[tuple[str | None, str | None]]:
    """The tool and argument of each `tool` end with status `ok`, among stream events as stored (`kind` and
    the event's fields): what a cited tool source must name to be consistent."""
    return frozenset(
        (e["name"], e["argument"]) for e in events if e["kind"] == "tool" and e["status"] == "ok"
    )


def returned_chunks(events: Sequence[Mapping[str, Any]]) -> frozenset[int]:
    """The chunk ids a question's retrieval hits and its `tool` events' calls returned, among stream events as
    stored: what an answer may cite. `events` is walked twice, so it is a sequence, never a one-pass
    iterable."""
    return frozenset(
        [
            *(hit["id"] for e in events if e["kind"] == "retrieval" for hit in e["hits"]),
            *(chunk for e in events if e["kind"] == "tool" for chunk in e["chunks"]),
        ]
    )


def consistency(trace: StoredTrace, claims: Sequence[Claim]) -> list[str]:
    """Why an answered question's trace disagrees with its answer (`claims`, as the visitor got them); empty
    when it agrees."""
    events: Sequence[Mapping[str, Any]] = trace.payload["events"]
    retrieved = returned_chunks(events)
    cited = dict.fromkeys(chunk for claim in claims for chunk in claim.sources)  # chunk ids, each once
    reasons = [f"cited chunk {chunk} not retrieved" for chunk in cited if chunk not in retrieved]
    returned = ok_calls(events)
    sources = {source.id: source for claim in claims for source in claim.tool_sources}  # each once
    reasons += [
        f"cited tool source {source.tool} not returned"
        for source in sources.values()
        if (source.tool, source.argument) not in returned
    ]
    spans = sum(span.cost_usd for span in trace.spans)
    if abs(trace.cost_usd - spans) > COST_TOLERANCE_USD:
        reasons.append(f"cost {trace.cost_usd} differs from spans {spans}")
    return reasons
