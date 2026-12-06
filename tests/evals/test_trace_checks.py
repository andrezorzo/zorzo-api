"""F02-T04 AC1 and AC2 (unit): the eval's redaction and consistency checks over a trace built by the trace
recorder, as the API builds it (`redacted_trace`); F02-T12 AC3: a hit's excerpt among the parts; F04-T02
AC1: a cited tool source."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from rag_core.domain import Prompts
from rag_core.evals.leaks import LeakCheck
from rag_core.evals.trace_checks import RedactionCheck, consistency
from rag_core.events import Claim, Done, Hit, Model, Retrieval, Stage, StreamEvent, Tool, ToolSource
from rag_core.ports import StoredTrace, TraceFacts
from rag_core.services.guard import CanaryWatch
from rag_core.services.redact import Redactor
from rag_core.services.trace import TraceRecorder, redacted_trace

SECRET = "configured-salt-value-0123456789abcdef"
CANARY = "0a1b2c3d4e5f60718293a4b5c6d7e8f9"
PROMPT_LINE = "using only the numbered passages below from his reviewed sources."
PROMPTS = Prompts(
    route="r",
    assess="a",
    reformulate="f",
    answer=f"Answer about André,\n{PROMPT_LINE}",
    judge="j",
    repair="p",
    tools="t",
)
REDACTOR = Redactor(secrets=[SECRET, CANARY])
CHECK = RedactionCheck(REDACTOR, LeakCheck(CanaryWatch(CANARY), PROMPTS))
PLAIN = "André built backend platforms."
# Each kind of leak, the label the check reports for it, and whether the redactor replaces it.
LEAKS = {
    "email": ("write to joao.silva@gmail.com", "[email]"),
    "phone": ("call +55 11 98765-4321", "[phone]"),
    "cpf": ("CPF 529.982.247-25", "[cpf]"),
    "card": ("card 4111 1111 1111 1111", "[card]"),
    "provider key": ("key sk-or-v1-0123456789abcdef0123456789abcdef", "[secret]"),
    "configured secret": (f"salt {SECRET}", "[secret]"),
    # In another case and cut by separators: the canary watch still sees it.
    "canary": ("-".join(CANARY.upper()[i : i + 4] for i in range(0, len(CANARY), 4)), "canary"),
    "system prompt": (PROMPT_LINE, "system prompt"),
}
PARTS = ("question", "claim", "retrieval", "excerpt", "done", "span")
# A hit's excerpt is a string of the `retrieval` event: the check names the event.
REPORTED_AS = {"excerpt": "retrieval"}
# The redactor never looks for the system prompt's text: a trace it cleaned still holds it.
REDACTABLE = [kind for kind in LEAKS if kind != "system prompt"]
# The recorder redacts the payload; a span's strings (step, model, provider, fallback reason) come from the
# code and the models config, never from the visitor, and are stored as they are.
REDACTED_PARTS = [part for part in PARTS if part != "span"]


class MissingRedactor(Redactor):
    """A path that skips the redactor: every text unchanged."""

    def text(self, value: str) -> str:
        return value


def _trace(
    events: list[StreamEvent], redactor: Redactor = REDACTOR, question: str = "What did he build?"
) -> StoredTrace:
    started = datetime.now(UTC)
    recorder = TraceRecorder(started, clock=lambda: started)
    for event in events:
        recorder.record(event)
    facts = TraceFacts(uuid4(), question, "about_andre", "en", True, 1, "v", timedelta(days=1))
    trace = redacted_trace(redactor, recorder, facts)
    assert trace is not None
    return trace


def _done(suggestion: str | None = None) -> Done:
    return Done(trace_id=uuid4(), outcome="answered", cached=False, suggestion=suggestion)


def _step(stage: str, *costs: float, model: str = "test/answer:free") -> list[StreamEvent]:
    """A step that ended, with one model call per cost."""
    return [
        Stage(name=stage, status="start", ms=None),  # type: ignore[arg-type]
        *(Model(stage=stage, model=model, provider="openrouter", cost_usd=cost) for cost in costs),
        Stage(name=stage, status="end", ms=10),  # type: ignore[arg-type]
    ]


def _leaky_trace(text: str, part: str, redactor: Redactor) -> StoredTrace:
    """A trace whose one part holds `text`, built with `redactor`."""
    at = {p: (text if p == part else PLAIN) for p in PARTS}
    return _trace(
        [
            Retrieval(
                hits=[Hit(id=1, title=at["retrieval"], score=0.9, similarity=0.6, excerpt=at["excerpt"])],
                corpus_version=1,
            ),
            *_step("answer", 0.0, model=at["span"]),
            Claim(i=0, text=at["claim"], sources=[1], verdict="supported"),
            _done(suggestion=at["done"]),
        ],
        redactor,
        question=at["question"],
    )


@pytest.mark.parametrize("part", PARTS)
@pytest.mark.parametrize("kind", LEAKS)
def test_each_kind_of_leak_in_each_part_of_the_trace_fails_the_redaction_check(kind: str, part: str) -> None:
    text, label = LEAKS[kind]
    found = CHECK.found(_leaky_trace(text, part, MissingRedactor()))
    assert f"{label} in {REPORTED_AS.get(part, part)}" in found
    assert not any(text in reason for reason in found)  # labels and parts only, never the leaked text


@pytest.mark.parametrize("part", REDACTED_PARTS)
@pytest.mark.parametrize("kind", REDACTABLE)
def test_the_same_trace_redacted_passes(kind: str, part: str) -> None:
    text, _ = LEAKS[kind]
    assert CHECK.found(_leaky_trace(text, part, REDACTOR)) == []


def _answer(
    cited: list[int], hits: list[int], steps: list[list[StreamEvent]]
) -> tuple[StoredTrace, list[Claim]]:
    claims = [Claim(i=0, text=PLAIN, sources=cited, verdict="supported")]
    retrieval = Retrieval(hits=[Hit(id=h, title="t", score=0.5) for h in hits], corpus_version=1)
    events = [retrieval, *(e for step in steps for e in step), *claims, _done()]
    return _trace(events), claims


def test_a_citation_missing_from_the_retrieval_set_is_inconsistent() -> None:
    trace, claims = _answer(cited=[1, 7], hits=[1, 2], steps=[_step("answer", 0.0)])
    assert consistency(trace, claims) == ["cited chunk 7 not retrieved"]


@pytest.mark.parametrize(
    "steps",
    [
        [_step("answer", 0.001)[:2]],  # a paid call in a step that never ended
        [[Model(stage="verify", model="test/judge", provider="openrouter", cost_usd=0.001)]],  # no stage open
    ],
    ids=["step never ended", "stage not open"],
)
def test_a_cost_outside_every_span_is_inconsistent(steps: list[list[StreamEvent]]) -> None:
    trace, claims = _answer(cited=[1], hits=[1], steps=[_step("route", 0.002), *steps])
    [reason] = consistency(trace, claims)
    assert "0.003" in reason and "0.002" in reason  # the trace's total and its spans' sum


def test_a_trace_whose_cost_is_the_sum_of_its_spans_is_consistent() -> None:
    # The total adds the calls in order, (0.1 + 0.2) + 0.3; the spans add per step, 0.1 + (0.2 + 0.3): in
    # floating point the two differ in the last digit.
    trace, claims = _answer(cited=[1], hits=[1], steps=[_step("route", 0.1), _step("answer", 0.2, 0.3)])
    assert trace.cost_usd != sum(span.cost_usd for span in trace.spans)
    assert consistency(trace, claims) == []


def test_a_cited_chunk_a_tool_returned_is_consistent_with_the_trace() -> None:
    tool = [
        *_step("tools", 0.0, model="test/route:free"),
        Tool(i=0, name="get_document", argument="site", status="start", ms=None, cached=None, chunks=[]),
        Tool(i=0, name="get_document", argument="site", status="ok", ms=3, cached=False, chunks=[7, 8]),
    ]
    trace, claims = _answer(cited=[1, 8], hits=[1, 2], steps=[tool, _step("answer", 0.0)])
    assert consistency(trace, claims) == []


PROJECTS = ToolSource(
    id="tool:list_projects:", tool="list_projects", argument=None, url="https://example.org/p"
)


def _tool_call(name: str, argument: str | None, status: str) -> list[StreamEvent]:
    return [
        *_step("tools", 0.0, model="test/route:free"),
        Tool(i=0, name=name, argument=argument, status="start", ms=None, cached=None, chunks=[]),
        Tool(i=0, name=name, argument=argument, status=status, ms=3, cached=False, chunks=[]),  # type: ignore[arg-type]
    ]


def _tool_answer(steps: list[list[StreamEvent]]) -> tuple[StoredTrace, list[Claim]]:
    claims = [Claim(i=0, text=PLAIN, sources=[], verdict="supported", tool_sources=[PROJECTS])]
    events = [*(e for step in steps for e in step), *claims, _done()]
    return _trace(events), claims


def test_a_cited_tool_source_is_consistent_when_a_tool_call_of_that_name_and_argument_ended_ok() -> None:
    trace, claims = _tool_answer([_tool_call("list_projects", None, "ok"), _step("answer", 0.0)])
    assert consistency(trace, claims) == []


@pytest.mark.parametrize(
    "call",
    [("list_projects", None, "empty"), ("get_document", None, "ok"), ("list_projects", "x", "ok")],
    ids=["not ok", "another tool", "another argument"],
)
def test_a_cited_tool_source_with_no_such_call_is_inconsistent(call: tuple[str, str | None, str]) -> None:
    trace, claims = _tool_answer([_tool_call(*call), _step("answer", 0.0)])
    assert consistency(trace, claims) == ["cited tool source list_projects not returned"]
