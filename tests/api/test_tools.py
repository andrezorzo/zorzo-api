"""F04-T01 AC1 to AC4: the tool step, read from `POST /api/v1/ask` as a stream.

The fake provider answers each step as in `test_answer.py`; the tool step's model call is scripted by its
schema title (`ToolCalls`). A question `route` sends to `about_andre`, which declares `get_document`, runs the
step between `rerank` and `assess`.
"""

import asyncio
import json
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.rows import dict_row
from rag_core.ports import StoreUnavailableError
from structlog.testing import capture_logs

from tests.api.test_answer import ANSWER_A, JUDGE, answer, routed, stages, verdicts
from tests.api.test_ask import ask
from tests.conftest import (
    ROOT,
    api_settings,
    build_app,
    create_migrated_database,
    drop_database,
    run_ingest,
)
from tests.contract.sse import Stream
from tests.fakes.openrouter import FakeOpenRouter, Reply

DOCUMENT = "site-design"
HANG_S = 60  # far past any deadline
FIXTURE_KEYS = ["faq-en", "narrativa-pt", "site-design"]
ADDED_DOCUMENT = """---
doc_key: notes-en
title: Notes
kind: site_doc
lang: en
authority: 1
reviewed_by_owner: true
---
# Notes

## Extra

A short extra note about the site.
"""


def tool_calls(*calls: tuple[str, str | None]) -> Reply:
    """One turn of the tool step: the calls it asks for; none is `done`."""
    return Reply(json.dumps({"calls": [{"tool": t, "argument": a} for t, a in calls]}))


DONE = tool_calls()


@pytest.fixture
def fake() -> FakeOpenRouter:
    return FakeOpenRouter()


@pytest.fixture
def client(corpus_database: str, fake: FakeOpenRouter) -> Iterator[TestClient]:
    with TestClient(build_app(api_settings(corpus_database), openrouter=fake)) as c:
        yield c


def chunks_of(url: str, doc_key: str) -> list[int]:
    """The chunk ids of a document of the active version, in order."""
    with psycopg.connect(url) as conn:
        rows = conn.execute(
            "SELECT c.id FROM chunks c JOIN documents d ON d.id = c.document_id "
            "JOIN corpus_versions v ON v.version = c.corpus_version "
            "WHERE d.doc_key = %s AND v.status = 'active' ORDER BY c.id",
            (doc_key,),
        ).fetchall()
    return [int(r[0]) for r in rows]


def tool_requests(fake: FakeOpenRouter) -> list[dict[str, Any]]:
    return [
        r.body
        for r in fake.requests
        if r.body.get("response_format", {}).get("json_schema", {}).get("schema", {}).get("title")
        == "ToolCalls"
    ]


def offered(body: dict[str, Any]) -> tuple[list[str], list[str]]:
    """The tools and argument values a tool step request offered."""
    item = body["response_format"]["json_schema"]["schema"]["properties"]["calls"]["items"]["properties"]
    values = next(o["enum"] for o in item["argument"]["anyOf"] if "enum" in o)
    return item["tool"]["enum"], values


def tool_events(stream: Stream) -> list[dict[str, Any]]:
    return [e.data for e in stream.only("tool")]


def outcome(stream: Stream) -> str:
    result: str = stream.only("done")[0].data["outcome"]
    return result


def answer_passages(fake: FakeOpenRouter) -> str:
    [body] = [r.body for r in fake.requests if r.model == ANSWER_A]
    content: str = body["messages"][0]["content"]
    return content


def script_answer(fake: FakeOpenRouter, *turns: Reply | str, claims: int = 1) -> None:
    """`route` to `about_andre`, the tool step's turns, then a sufficient `assess`, an answer citing the first
    `claims` passages and a judge that supports them."""
    fake.script_schema("RouteResult", routed())
    fake.script_schema("ToolCalls", *turns)
    fake.script_schema("AssessResult", Reply(json.dumps({"sufficient": True})))
    fake.script(ANSWER_A, answer([(f"Claim {n}.", [n]) for n in range(1, claims + 1)]))
    fake.script(JUDGE, verdicts(*[(n, "supported") for n in range(claims)]))


# -- AC1: get_document opens a document and its claims cite its chunks -------------------------------------


def test_a_tool_intent_opens_a_document_with_get_document_and_its_claims_cite_its_chunks(
    client: TestClient, fake: FakeOpenRouter, corpus_database: str
) -> None:
    document = chunks_of(corpus_database, DOCUMENT)
    script_answer(fake, tool_calls(("get_document", DOCUMENT)), DONE, claims=len(document))
    stream = ask(client)

    assert stages(stream)[3:7] == ["retrieve", "rerank", "tools", "assess"]
    [first, *_] = tool_requests(fake)
    assert offered(first) == (["get_document"], FIXTURE_KEYS)
    assert tool_events(stream) == [
        {"i": 0, "name": "get_document", "argument": DOCUMENT, "status": "start", "ms": None, "cached": None,
         "chunks": []},
        {"i": 0, "name": "get_document", "argument": DOCUMENT, "status": "ok",
         "ms": tool_events(stream)[1]["ms"], "cached": False, "chunks": document},
    ]  # fmt: skip
    prompt = answer_passages(fake)
    assert prompt.index('<passage n="1" title="How this site works"') < prompt.index('<passage n="2"')
    claims = [e.data for e in stream.only("claim")]
    assert [c["sources"] for c in claims] == [[chunk] for chunk in document]
    assert {c["verdict"] for c in claims} == {"supported"}
    assert outcome(stream) == "answered"


def test_the_document_values_follow_the_active_corpus_version(fake: FakeOpenRouter, tmp_path: Path) -> None:
    source = tmp_path / "corpus"
    shutil.copytree(ROOT / "tests/fixtures/corpus", source)
    url = create_migrated_database()
    try:
        assert run_ingest(url, tmp_path / "data", "--source", str(source), "--activate").returncode == 0
        with TestClient(build_app(api_settings(url), openrouter=fake)) as client:
            fake.script_schema("RouteResult", routed(), routed())
            ask(client)
            (source / "notes-en.md").write_text(ADDED_DOCUMENT)
            result = run_ingest(url, tmp_path / "data", "--source", str(source), "--activate")
            assert result.returncode == 0, result.stdout + result.stderr
            ask(client)
        first, second = tool_requests(fake)
        assert offered(first)[1] == FIXTURE_KEYS
        assert offered(second)[1] == sorted([*FIXTURE_KEYS, "notes-en"])
    finally:
        drop_database(url)


# -- AC2: a call outside the intent's tools or their values is refused -------------------------------------


def trace_spans(url: str, stream: Stream) -> list[dict[str, Any]]:
    trace_id = stream.only("done")[0].data["trace_id"]
    with psycopg.connect(url, row_factory=dict_row) as conn:
        return conn.execute(
            "SELECT * FROM trace_spans WHERE trace_id = %s ORDER BY id", (trace_id,)
        ).fetchall()


class CountingReads:
    """Counts the store's document reads of the app under `client`, and fails them when told."""

    def __init__(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch, failure: str | None = None
    ) -> None:
        store = client.app.state.vector_store  # type: ignore[attr-defined]
        real = store.document_chunks
        self.reads = 0

        async def document_chunks(version: int, doc_key: str) -> list[Any]:
            self.reads += 1
            if failure == "error":
                raise StoreUnavailableError("OperationalError")
            if failure == "hang":
                await asyncio.sleep(HANG_S)
            result: list[Any] = await real(version, doc_key)
            return result

        monkeypatch.setattr(store, "document_chunks", document_chunks)


@pytest.mark.parametrize(
    ("call", "name"),
    [(("get_document", "no-such-doc"), "get_document"), (("github_activity", "zorzo-api"), None)],
    ids=["value outside the enum", "tool the registry lacks"],
)
def test_a_call_outside_the_intents_tools_or_their_values_is_refused_without_running_and_ends_the_step(
    client: TestClient,
    fake: FakeOpenRouter,
    corpus_database: str,
    monkeypatch: pytest.MonkeyPatch,
    call: tuple[str, str],
    name: str | None,
) -> None:
    reads = CountingReads(client, monkeypatch)
    script_answer(fake, tool_calls(call), DONE)
    stream = ask(client)

    [request] = tool_requests(fake)  # no second turn
    assert offered(request)[0] == ["get_document"]
    assert [(e["name"], e["argument"], e["status"], e["chunks"]) for e in tool_events(stream)] == [
        (name, None, "start", []),
        (name, None, "refused", []),
    ]
    assert reads.reads == 0
    assert stages(stream)[5:] == ["tools", "assess", "answer", "verify"]
    assert outcome(stream) == "answered"
    [span] = [s for s in trace_spans(corpus_database, stream) if s["step"] == "tool"]
    assert (span["tool"], span["argument"], span["status"]) == (name, None, "refused")


# -- AC3: the step's caps and endings ----------------------------------------------------------------------

NOTHING_FOUND = "zyxwvut qqqq"  # retrieves no passage: every document a tool opens is new
# Retrieves both of `site-design`'s chunks, so opening it adds no passage.
SITE_QUESTION = "hybrid search rerank cross-encoder retrieval verification claims judge"
# The tool step's deadline (the steps before `answer` less one `route` call) passes about a second in, while
# a `route` call alone could take two: the deadline, not the call's own limit, ends a hung turn.
DEADLINE_LIMITS: dict[str, object] = {"request_deadline": 6, "answer_reserve": 3, "timeout_route": 2}


def script_from(fake: FakeOpenRouter, standalone: str, *turns: Reply | str) -> None:
    script_answer(fake, *turns)
    fake.schema_scripts["RouteResult"].clear()
    fake.script_schema("RouteResult", routed(standalone=standalone))


def test_the_step_stops_at_max_tool_calls(corpus_database: str, fake: FakeOpenRouter) -> None:
    script_from(fake, NOTHING_FOUND, tool_calls(*[("get_document", k) for k in FIXTURE_KEYS]), DONE)
    app = build_app(api_settings(corpus_database), limits={"max_tool_calls": 2}, openrouter=fake)
    with TestClient(app) as client:
        stream = ask(client)
    events = tool_events(stream)
    assert [(e["argument"], e["status"]) for e in events] == [
        ("faq-en", "start"), ("faq-en", "ok"), ("narrativa-pt", "start"), ("narrativa-pt", "ok"),
    ]  # fmt: skip
    assert len(tool_requests(fake)) == 1
    assert outcome(stream) == "answered"


def test_the_step_stops_at_max_loop_model_calls(client: TestClient, fake: FakeOpenRouter) -> None:
    turns = [tool_calls(("get_document", k)) for k in FIXTURE_KEYS]
    script_from(fake, NOTHING_FOUND, *turns)
    stream = ask(client)
    limits = client.app.state.limits  # type: ignore[attr-defined]
    assert len(tool_requests(fake)) == limits.max_loop_model_calls
    ended = [e["argument"] for e in tool_events(stream) if e["status"] != "start"]
    assert ended == FIXTURE_KEYS[: limits.max_loop_model_calls]
    assert outcome(stream) == "answered"


def test_a_repeated_call_returns_the_memoized_result_and_ends_the_step(
    client: TestClient, fake: FakeOpenRouter, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads = CountingReads(client, monkeypatch)
    script_from(fake, NOTHING_FOUND, tool_calls(("get_document", DOCUMENT), ("get_document", DOCUMENT)), DONE)
    stream = ask(client)
    first, second = [e for e in tool_events(stream) if e["status"] != "start"]
    assert (first["cached"], second["cached"], second["ms"]) == (False, True, 0)
    assert second["chunks"] == first["chunks"] and first["chunks"]
    assert reads.reads == 1
    assert len(tool_requests(fake)) == 1


def test_a_call_that_adds_no_passage_ends_the_step(
    client: TestClient, fake: FakeOpenRouter, corpus_database: str
) -> None:
    script_from(fake, SITE_QUESTION, tool_calls(("get_document", DOCUMENT)), DONE)
    stream = ask(client)
    retrieved = {h["id"] for h in stream.only("retrieval")[0].data["hits"]}
    assert set(chunks_of(corpus_database, DOCUMENT)) <= retrieved  # the scenario's premise
    assert [e["status"] for e in tool_events(stream)] == ["start", "ok"]
    assert len(tool_requests(fake)) == 1


def test_the_step_ends_at_its_deadline_and_the_run_still_answers(
    corpus_database: str, fake: FakeOpenRouter
) -> None:
    script_answer(fake, "hang")
    with TestClient(
        build_app(api_settings(corpus_database), limits=DEADLINE_LIMITS, openrouter=fake)
    ) as client:
        stream = ask(client)
    assert stages(stream)[5:] == ["tools", "assess", "answer", "verify"]
    assert not stream.only("degraded") and not stream.only("tool")
    assert outcome(stream) == "answered"


def test_the_longest_path_of_a_tool_intent_stays_under_the_recursion_backstop(
    client: TestClient, fake: FakeOpenRouter
) -> None:
    fake.script_schema("RouteResult", routed())
    fake.script_schema("ToolCalls", tool_calls(("get_document", DOCUMENT)), DONE)
    fake.script_schema("AssessResult", Reply(json.dumps({"sufficient": False})))
    fake.script_schema("ReformulateResult", Reply(json.dumps({"query": "AWS Lambda Kinesis"})))
    fake.script(ANSWER_A, answer([("Claim 1.", [1])]))
    fake.script_schema("Verdicts", verdicts((0, "unsupported")), verdicts((0, "supported")))
    fake.script_schema("AnswerContract", answer([("Claim 1.", [1])]))
    with capture_logs() as logs:
        stream = ask(client)
    assert stages(stream)[3:] == [
        "retrieve", "rerank", "tools", "assess", "reformulate", "retrieve", "rerank", "answer", "verify",
        "repair", "verify",
    ]  # fmt: skip
    assert outcome(stream) == "answered"
    assert not [line for line in logs if line["event"] == "recursion_limit"]


def test_with_no_passage_and_no_tool_result_the_run_abstains(
    client: TestClient, fake: FakeOpenRouter
) -> None:
    script_from(fake, NOTHING_FOUND, DONE)
    stream = ask(client)
    assert stream.only("retrieval")[0].data["hits"] == []
    assert "assess" not in stages(stream)
    assert outcome(stream) == "abstained"


# -- AC4: failures leave the retrieved passages ------------------------------------------------------------


@pytest.mark.parametrize("failure", ["error", "hang"])
def test_a_failing_tool_leaves_the_retrieved_passages_and_the_run_answers(
    corpus_database: str, fake: FakeOpenRouter, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    app = build_app(api_settings(corpus_database), limits={"timeout_get_document": 0.2}, openrouter=fake)
    with TestClient(app) as client:
        reads = CountingReads(client, monkeypatch, failure)
        script_answer(fake, tool_calls(("get_document", DOCUMENT)), DONE)
        stream = ask(client)
    assert reads.reads == 2  # one retry
    end = tool_events(stream)[-1]
    assert (end["status"], end["chunks"]) == ("unavailable", [])
    retrieved = [h["id"] for h in stream.only("retrieval")[0].data["hits"]]
    assert [e.data["sources"] for e in stream.only("claim")] == [[retrieved[0]]]
    assert not stream.only("degraded")
    assert outcome(stream) == "answered"


def test_a_loop_model_failing_on_every_entry_ends_the_step_with_no_call(
    client: TestClient, fake: FakeOpenRouter
) -> None:
    script_answer(fake)
    fake.respond("ToolCalls", lambda _: Reply("not the schema"))
    stream = ask(client)
    assert tool_requests(fake) and not stream.only("tool")
    assert stages(stream)[5:] == ["tools", "assess", "answer", "verify"]
    assert not stream.only("degraded")
    assert outcome(stream) == "answered"
