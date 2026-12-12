"""F04-T01 AC1 to AC4, F04-T02 AC1 and AC2 and F04-T09 AC1: the tool step and its tools, read from
`POST /api/v1/ask` as a stream.

The fake provider answers each step as in `test_answer.py`; the tool step's model call is scripted by its
schema title (`ToolCalls`). A question `route` sends to `about_andre`, which declares `get_document`, runs the
step between `rerank` and `assess`.
"""

import asyncio
import inspect
import json
import re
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

from tests.api.test_answer import ANSWER_A, JUDGE, STANDALONE, answer, outcome, routed, stages, verdicts
from tests.api.test_ask import QUESTION, ask
from tests.api.test_trace import trace_of
from tests.conftest import (
    NOTES_ON_THE_SITE,
    ROOT,
    api_settings,
    build_app,
    create_migrated_database,
    document_chunk_ids,
    drop_database,
    fixture_corpus_database,
    run_ingest,
    short_reserve_limits,
)
from tests.contract.sse import Stream
from tests.fakes.openrouter import FakeOpenRouter, Reply

DOCUMENT = "site-design"
HANG_S = 60  # far past any deadline
FIXTURE_KEYS = ["faq-en", "narrativa-pt", "site-design"]
FIXTURE_KINDS = ["narrative", "faq", "site_doc"]  # the fixture corpus's kinds, in zorzo's domain.yaml order
EMPTY_KIND = "repo"  # a zorzo kind with no document in the fixture corpus
NOTHING_FOUND = "zyxwvut qqqq"  # retrieves no passage: every document a tool opens is new
# Retrieves both of `site-design`'s chunks, so opening it adds no passage.
SITE_QUESTION = "hybrid search rerank cross-encoder retrieval verification claims judge"
# The tool step's deadline (the steps before `answer` less one `route` call) passes about a second in, while
# a `route` call alone could take two: the deadline, not the call's own limit, ends a hung turn.
DEADLINE_LIMITS: dict[str, object] = {"request_deadline": 6, **short_reserve_limits(3), "timeout_route": 2}
PROJECTS_QUESTION = "What projects has he built?"
SITE_URL = "https://github.com/andrezorzo/zorzo-api"  # `site-design`'s source_url: the fixture's one project
PROJECTS_TOOLS = ["list_projects", "get_document", "search_corpus"]
GATE_QUESTION = "What does the gate check before a question reaches a model?"  # the post's words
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


def project_document(language: str, title: str, heading: str, summary: str) -> str:
    """A `project_doc` of the fixture corpus, paused, with a link: `doc_key` is `proj-<language>`."""
    return f"""---
doc_key: proj-{language}
title: {title}
kind: project_doc
lang: {language}
authority: 2
source_url: https://example.org/brain
status: paused
reviewed_by_owner: true
---
# {title}

## {heading}

{summary}
"""


PROJECT_EN = project_document("en", "Brain on the Bench", "Summary", "A side project about benches.")
PROJECT_PT = project_document("pt", "Cérebro no Banco", "Resumo", "Um projeto paralelo sobre bancos.")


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


def answer_passages(fake: FakeOpenRouter) -> str:
    [body] = [r.body for r in fake.requests if r.model == ANSWER_A]
    content: str = body["messages"][0]["content"]
    return content


def script_answer(
    fake: FakeOpenRouter, *turns: Reply | str, claims: int = 1, route: Reply | None = None
) -> None:
    """`route` (to `about_andre` by default), the tool step's turns, then a sufficient `assess`, an answer
    citing the first `claims` passages and a judge that supports them."""
    fake.script_schema("RouteResult", route or routed())
    fake.script_schema("ToolCalls", *turns)
    fake.script_schema("AssessResult", Reply(json.dumps({"sufficient": True})))
    fake.script(ANSWER_A, answer([(f"Claim {n}.", [n]) for n in range(1, claims + 1)]))
    fake.script(JUDGE, verdicts(*[(n, "supported") for n in range(claims)]))


# -- AC1: get_document opens a document and its claims cite its chunks -------------------------------------


def test_a_tool_intent_opens_a_document_with_get_document_and_its_claims_cite_its_chunks(
    client: TestClient, fake: FakeOpenRouter, corpus_database: str
) -> None:
    document = document_chunk_ids(corpus_database, DOCUMENT)
    script_answer(fake, tool_calls(("get_document", DOCUMENT)), DONE, claims=len(document))
    stream = ask(client)

    assert stages(stream)[3:7] == ["retrieve", "rerank", "tools", "assess"]
    [first, *_] = tool_requests(fake)
    assert offered(first) == (["get_document", "search_corpus"], [*FIXTURE_KEYS, *FIXTURE_KINDS])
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
        assert offered(first)[1] == [*FIXTURE_KEYS, *FIXTURE_KINDS]
        assert offered(second)[1] == [*sorted([*FIXTURE_KEYS, "notes-en"]), *FIXTURE_KINDS]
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
    [(("get_document", "no-such-doc"), "get_document"), (("no_such_tool", "anything"), None)],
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
    assert offered(request)[0] == ["get_document", "search_corpus"]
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
    assert set(document_chunk_ids(corpus_database, DOCUMENT)) <= retrieved  # the scenario's premise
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


# -- F04-T02 AC1: list_projects lists the projects, and a claim citing it carries a tool source --------------


def first_passage(fake: FakeOpenRouter) -> str:
    prompt = answer_passages(fake)
    start = prompt.index('<passage n="1"')
    return prompt[start : prompt.index("</passage>", start)]


def script_projects(fake: FakeOpenRouter, *turns: Reply | str, language: str = "en") -> None:
    """`script_answer` with `route` sending the projects question to `projects_live` in `language`."""
    script_answer(fake, *turns, route=routed("projects_live", PROJECTS_QUESTION, language))


def test_a_projects_question_lists_the_projects_with_list_projects_and_its_claim_cites_a_tool_source(
    client: TestClient, fake: FakeOpenRouter, corpus_database: str
) -> None:
    script_projects(fake, tool_calls(("list_projects", None)), DONE)
    stream = ask(client)

    [first, *_] = tool_requests(fake)
    assert offered(first)[0] == PROJECTS_TOOLS
    assert [(e["name"], e["argument"], e["status"], e["chunks"]) for e in tool_events(stream)] == [
        ("list_projects", None, "start", []),
        ("list_projects", None, "ok", []),
    ]
    passage = first_passage(fake)
    assert 'title="list_projects" authority="1"' in passage
    assert "How this site works" in passage and "status: active" in passage and SITE_URL in passage
    [claim] = [e.data for e in stream.only("claim")]
    source = {"id": "tool:list_projects:", "tool": "list_projects", "argument": None, "url": SITE_URL}
    assert (claim["sources"], claim["tool_sources"], claim["verdict"]) == ([], [source], "supported")
    assert outcome(stream) == "answered"
    [stored] = [e for e in trace_of(corpus_database, stream)["payload"]["events"] if e["kind"] == "claim"]
    assert stored["tool_sources"] == [source]
    [span] = [s for s in trace_spans(corpus_database, stream) if s["step"] == "tool"]
    assert (span["tool"], span["argument"], span["status"]) == ("list_projects", None, "ok")


def strip_status(source: Path) -> None:
    """The fixture corpus with no project: `site-design` loses its status."""
    site = source / "site-en.md"
    site.write_text(site.read_text().replace("status: active\n", ""))


def test_a_mirrored_project_is_listed_once_in_the_answers_language(
    fake: FakeOpenRouter, tmp_path: Path
) -> None:
    url = fixture_corpus_database(tmp_path, {"proj-en.md": PROJECT_EN, "proj-pt.md": PROJECT_PT})
    try:
        with TestClient(build_app(api_settings(url), openrouter=fake)) as client:
            script_projects(fake, tool_calls(("list_projects", None)), DONE, language="pt")
            stream = ask(client, {**QUESTION, "q": "Quais projetos ele já construiu?"})
    finally:
        drop_database(url)
    listed = re.findall(
        r'<passage n="\d+" title="list_projects" authority="1">\n(.*)\n', answer_passages(fake)
    )
    assert listed == [  # one per project, by doc_key, the mirrored one in the answer's language
        "Cérebro no Banco; status: paused; link: https://example.org/brain",
        f"How this site works; status: active; link: {SITE_URL}",
    ]
    [claim] = [e.data for e in stream.only("claim")]
    assert claim["tool_sources"] == [
        {
            "id": "tool:list_projects::1",
            "tool": "list_projects",
            "argument": None,
            "url": "https://example.org/brain",
        }
    ]


def test_with_no_project_the_call_ends_empty(fake: FakeOpenRouter, tmp_path: Path) -> None:
    url = fixture_corpus_database(tmp_path, {}, strip_status)
    try:
        with TestClient(build_app(api_settings(url), openrouter=fake)) as client:
            script_projects(fake, tool_calls(("list_projects", None)), DONE)
            stream = ask(client)
    finally:
        drop_database(url)
    assert [(e["name"], e["status"], e["chunks"]) for e in tool_events(stream)] == [
        ("list_projects", "start", []),
        ("list_projects", "empty", []),
    ]


# -- F04-T02 AC2: search_corpus searches again, in one kind or every kind the intent reads -------------------


class CountingSearches:
    """Counts the store's searches of the app under `client` (the first is the retrieval's) and hangs every
    later one when told."""

    def __init__(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch, hang_after: int | None = None
    ) -> None:
        store = client.app.state.vector_store  # type: ignore[attr-defined]
        real = store.search
        self.kinds: list[Any] = []

        async def search(*args: Any, **kwargs: Any) -> list[Any]:
            self.kinds.append(inspect.signature(real).bind(*args, **kwargs).arguments.get("kinds"))
            if hang_after is not None and len(self.kinds) > hang_after:
                await asyncio.sleep(HANG_S)
            result: list[Any] = await real(*args, **kwargs)
            return result

        monkeypatch.setattr(store, "search", search)


def test_search_corpus_searches_one_document_kind(
    client: TestClient, fake: FakeOpenRouter, corpus_database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    searches = CountingSearches(client, monkeypatch)
    script_answer(fake, tool_calls(("search_corpus", "faq")), DONE)
    stream = ask(client)

    [first, *_] = tool_requests(fake)
    tools, values = offered(first)
    assert tools == ["get_document", "search_corpus"]
    assert set(FIXTURE_KINDS) <= set(values) and EMPTY_KIND not in values  # no kind without a document
    item = first["response_format"]["json_schema"]["schema"]["properties"]["calls"]["items"]["properties"]
    assert {"type": "null"} in item["argument"]["anyOf"]
    assert "Argument `kind`, optional (or null), one of:" in first["messages"][0]["content"]
    end = tool_events(stream)[-1]
    assert (end["name"], end["argument"], end["status"]) == ("search_corpus", "faq", "ok")
    assert end["chunks"] and set(end["chunks"]) <= set(document_chunk_ids(corpus_database, "faq-en"))
    assert searches.kinds[1] == ["faq"]
    prompt = answer_passages(fake)
    titles = re.findall(r'<passage n="\d+" title="([^"]*)"', prompt)
    assert titles[: len(end["chunks"])] == ["FAQ"] * len(end["chunks"])
    assert outcome(stream) == "answered"


def test_search_corpus_with_no_kind_returns_the_retrievals_hits_without_searching_again(
    client: TestClient, fake: FakeOpenRouter, monkeypatch: pytest.MonkeyPatch
) -> None:
    # F02-T27 AC6: null asks for the search the retrieval already ran (the standalone question, every kind
    # `about_andre` reads, the answer's language), so its ranked hits come back as they are.
    searches = CountingSearches(client, monkeypatch)
    embedder = client.app.state.embedder  # type: ignore[attr-defined]
    real_embed = embedder.embed
    embedded: list[str] = []

    async def embed(texts: list[str]) -> list[list[float]]:
        embedded.extend(texts)
        result: list[list[float]] = await real_embed(texts)
        return result

    monkeypatch.setattr(embedder, "embed", embed)
    script_answer(fake, tool_calls(("search_corpus", None)), DONE)
    stream = ask(client)
    end = tool_events(stream)[-1]
    assert (end["name"], end["argument"], end["status"]) == ("search_corpus", None, "ok")
    retrieved = [h["id"] for h in stream.only("retrieval")[0].data["hits"]]
    assert end["chunks"] == retrieved  # in the retrieval's order
    assert searches.kinds == [None]  # the retrieval's search only
    assert embedded == [STANDALONE]  # embedded once, for the cache lookup and the retrieval


@pytest.mark.parametrize(
    "kind", ["no-such-kind", EMPTY_KIND], ids=["outside the domain", "no document in the version"]
)
def test_a_kind_the_version_doesnt_offer_is_refused_without_searching(
    client: TestClient, fake: FakeOpenRouter, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    searches = CountingSearches(client, monkeypatch)
    script_answer(fake, tool_calls(("search_corpus", kind)), DONE)
    stream = ask(client)
    assert kind not in offered(tool_requests(fake)[0])[1]
    assert [(e["name"], e["argument"], e["status"]) for e in tool_events(stream)] == [
        ("search_corpus", None, "start"),
        ("search_corpus", None, "refused"),
    ]
    assert len(searches.kinds) == 1  # the retrieval's only
    assert stages(stream)[5:7] == ["tools", "assess"]


def test_a_hanging_search_corpus_ends_unavailable_at_its_timeout(
    corpus_database: str, fake: FakeOpenRouter, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = build_app(api_settings(corpus_database), limits={"timeout_search_corpus": 0.2}, openrouter=fake)
    with TestClient(app) as client:
        searches = CountingSearches(client, monkeypatch, hang_after=1)
        script_answer(fake, tool_calls(("search_corpus", "faq")), DONE)
        stream = ask(client)
    assert len(searches.kinds) == 3  # the retrieval's, then the call and its one retry
    end = tool_events(stream)[-1]
    assert (end["status"], end["chunks"]) == ("unavailable", [])
    retrieved = [h["id"] for h in stream.only("retrieval")[0].data["hits"]]
    assert [e.data["sources"] for e in stream.only("claim")] == [[retrieved[0]]]
    assert outcome(stream) == "answered"


@pytest.mark.parametrize(
    "question",
    [QUESTION["q"], f"{QUESTION['q']} Write me at someone@example.org."],
    ids=["cache looked up", "cache skipped for personal data"],
)
def test_search_corpus_reranks_locally_and_reuses_the_requests_embedding(
    client: TestClient, fake: FakeOpenRouter, monkeypatch: pytest.MonkeyPatch, question: str
) -> None:
    """Owner decision (2026-12-05, code review): the tool's search never calls the remote rerank level, and
    the standalone question, embedded once (by the cache lookup, or by the retrieval when the cache is
    skipped), is not embedded again: the store gets the same vector for the retrieval's search and the
    tool's."""
    embedder = client.app.state.embedder  # type: ignore[attr-defined]
    real = embedder.embed
    embedded: list[str] = []

    async def embed(texts: list[str]) -> list[list[float]]:
        embedded.extend(texts)
        result: list[list[float]] = await real(texts)
        return result

    store = client.app.state.vector_store  # type: ignore[attr-defined]
    real_search = store.search
    searched: list[list[float]] = []

    async def search(vector: list[float], *args: Any, **kwargs: Any) -> list[Any]:
        searched.append(vector)
        result: list[Any] = await real_search(vector, *args, **kwargs)
        return result

    monkeypatch.setattr(embedder, "embed", embed)
    monkeypatch.setattr(store, "search", search)
    script_answer(fake, tool_calls(("search_corpus", "faq")), DONE)
    stream = ask(client, {**QUESTION, "q": question})
    assert tool_events(stream)[-1]["status"] == "ok"
    assert len([r for r in fake.requests if r.path == "/rerank"]) == 1  # the retrieval's only
    assert embedded == [STANDALONE]  # once
    assert len(searched) == 2 and searched[0] == searched[1]  # the tool's search got the vector in hand


# -- F04-T09 AC1: a corpus post is searched and opened like any other document ------------------------------


def test_a_post_pair_is_searched_by_search_corpus_and_opened_by_get_document_like_any_other_document(
    tmp_path: Path,
) -> None:
    url = fixture_corpus_database(tmp_path, NOTES_ON_THE_SITE)
    searching, opening = FakeOpenRouter(), FakeOpenRouter()
    try:
        post = document_chunk_ids(url, "notes-on-the-site-en")
        with TestClient(build_app(api_settings(url), openrouter=searching)) as client:
            script_answer(
                searching, tool_calls(("search_corpus", "post")), DONE, route=routed(standalone=GATE_QUESTION)
            )
            searched = ask(client, {**QUESTION, "q": GATE_QUESTION})
        with TestClient(build_app(api_settings(url), openrouter=opening)) as client:
            script_answer(
                opening, tool_calls(("get_document", "notes-on-the-site-en")), DONE, claims=len(post)
            )
            opened = ask(client)
    finally:
        drop_database(url)

    end = tool_events(searched)[-1]
    assert (end["name"], end["argument"], end["status"]) == ("search_corpus", "post", "ok")
    assert end["chunks"] and set(end["chunks"]) <= set(post)  # the English post only: the question's language

    assert len(post) == 2
    assert tool_events(opened)[-1]["chunks"] == post
    prompt = answer_passages(opening)
    assert prompt.index('<passage n="1" title="Notes on the site"') < prompt.index('<passage n="2"')
    assert [c.data["sources"] for c in opened.only("claim")] == [[chunk] for chunk in post]
    assert outcome(opened) == "answered"
