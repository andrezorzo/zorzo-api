"""The tool calls of a trace (LLD "Dashboard pages", "Tool calls on the trace"; F04-T04): the labels of their
statuses, the calls a deadline cut, the marks of the calls that returned a passage, and the tool passages
listed next to the retrieved chunks.

The tool spans themselves are timeline rows (`views._row`). The tool passages are what the trace stores of
what the tools returned: every chunk a call returned that isn't among the retrieval hits, read from the
database by id (the stored `tool` end carries the ids only), then each passage a claim cites that isn't a
chunk (`claim.tool_sources`), listed only when its call is in the trace and ended `ok` (LLD "6.5 Tools"). A
`list_projects` passage no claim cites isn't stored, so it isn't listed; its call still shows in the timeline.
A tool passage, and a retrieval hit a tool also returned, is marked by the calls that returned it.
`fetched_at` is never read: it is reserved and always null (LLD "4. Data").
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from django.db import connection
from django.utils.translation import pgettext_lazy

from pages import format as fmt
from pages.labels import SEPARATOR

TOOL_STATUSES = {
    "ok": pgettext_lazy("tool status", "ok"),
    "empty": pgettext_lazy("tool status", "nothing found"),
    "unavailable": pgettext_lazy("tool status", "unavailable"),
    "refused": pgettext_lazy("tool status", "refused"),
}
# Only the start of a chunk is read: enough for its excerpt, with room for whitespace runs that flatten; a
# chunk longer than the read is flagged cut, so its excerpt ends with the mark (F02-T34).
EXCERPT_READ_FACTOR = 4
EXCERPT_READ_CHARS = EXCERPT_READ_FACTOR * fmt.EXCERPT_CHARS
TOOL_CHUNKS_SQL = """
SELECT c.id, d.title, left(c.content, %(read)s), length(c.content) > %(read)s
FROM chunks c JOIN documents d ON d.id = c.document_id
WHERE c.id = ANY(%(ids)s)
"""


@dataclass
class CutCall:
    """A tool call that started and never ended: its `start` has no end with the same `i`."""

    tool: str | None
    argument: str | None


@dataclass
class Source:
    """A source the trace page lists: a retrieval hit or a tool passage; the page sets `cited` and
    `number`."""

    key: int | str  # what a claim cites: the chunk id, or a tool source's passage id
    title: str  # a chunk's document title ("#<id>" when the chunk is gone); a tool source's passage id
    excerpt: str | None  # None for a tool source, a chunk that is gone and a hit stored before F02-T12
    # A tool passage's or a hit's calls: "<tool> · <argument>", or "<tool>" for a call with none.
    marks: list[str] = field(default_factory=list)
    link: str | None = None  # a tool source's web link
    score: str | None = None  # a hit's rerank score
    similarity: str | None = None  # a hit's; None when only the full-text search found it
    cited: bool = False
    number: int = 0


def mark(tool: str | None, argument: str | None) -> str:
    return SEPARATOR.join(part for part in (tool or "", argument) if part)


def cut_calls(events: Iterable[dict[str, Any]]) -> list[CutCall]:
    """The stored `tool` events' calls whose `start` has no end, in call order."""
    started: dict[int, CutCall] = {}
    for event in events:
        if event["status"] == "start":
            started[event["i"]] = CutCall(event.get("name"), event.get("argument"))
        else:
            started.pop(event["i"], None)
    return list(started.values())


def tool_passages(
    events: list[dict[str, Any]],
    hits: list[dict[str, Any]],
    claims: list[dict[str, Any]],
) -> tuple[list[Source], dict[int, list[str]]]:
    """The tool chunks not among the hits, then the cited tool sources whose call ended `ok`; and
    `chunk_marks(events)`, which the hits' marks read too."""
    marks = chunk_marks(events)
    return _chunk_passages(marks, hits) + _source_passages(_ends(events), claims), marks


def reused_passages(claims: list[dict[str, Any]]) -> list[Source]:
    """The sources of a trace served from the answer cache (F02-T52), which has no retrieval and no tool
    events: the chunks its stored claims cite, each once in citation order, read from the corpus by id
    ("#<id>" and no excerpt for one that is gone), then the tool sources they cite, each once, with its call
    and link, listed from the claim itself (the earlier run made the call). No scores: the cache doesn't keep
    them."""
    chunks = list(dict.fromkeys(chunk for claim in claims for chunk in claim["sources"]))
    rows = _chunk_rows(chunks)
    found = [
        Source(chunk, rows[chunk][0], fmt.excerpt(rows[chunk][1], cut=rows[chunk][2]))
        if chunk in rows
        else Source(chunk, f"#{chunk}", None)
        for chunk in chunks
    ]
    tools: dict[str, Source] = {}
    for claim in claims:
        for source in claim.get("tool_sources", []):  # a claim stored before F04-T02 has none
            tools.setdefault(
                source["id"],
                Source(
                    source["id"],
                    source["id"],
                    None,
                    [mark(source["tool"], source["argument"])],
                    fmt.web_link(source.get("url")),
                ),
            )
    return [*found, *tools.values()]


def chunk_marks(events: Iterable[dict[str, Any]]) -> dict[int, list[str]]:
    """Each chunk the calls returned, in the order they returned them, with the marks of the calls that
    returned it: a tool passage's, and a retrieval hit's that a tool also returned."""
    marks: dict[int, list[str]] = {}
    for end in _ends(events):
        for chunk in end.get("chunks", []):
            shown = marks.setdefault(chunk, [])
            if (call := mark(end.get("name"), end.get("argument"))) not in shown:
                shown.append(call)
    return marks


def _ends(events: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    return [event for event in events if event["status"] != "start"]


def _chunk_passages(marks: dict[int, list[str]], hits: list[dict[str, Any]]) -> list[Source]:
    """The chunks the calls returned that aren't among the hits, with their title and excerpt."""
    hit_ids = {hit["id"] for hit in hits}
    new = {chunk: shown for chunk, shown in marks.items() if chunk not in hit_ids}
    rows = _chunk_rows(list(new))
    return [
        Source(chunk, rows[chunk][0], fmt.excerpt(rows[chunk][1], cut=rows[chunk][2]), shown)
        if chunk in rows
        else Source(chunk, f"#{chunk}", None, shown)
        for chunk, shown in new.items()
    ]


def _source_passages(ends: list[dict[str, Any]], claims: list[dict[str, Any]]) -> list[Source]:
    """The tool sources the claims cite, in citation order, each once, when their call ended `ok`."""
    ok = {(end.get("name"), end.get("argument")) for end in ends if end["status"] == "ok"}
    passages: dict[str, Source] = {}
    for claim in claims:
        for source in claim.get("tool_sources", []):  # a claim stored before F04-T02 has none
            if source["id"] in passages or (source["tool"], source["argument"]) not in ok:
                continue
            call = mark(source["tool"], source["argument"])
            link = fmt.web_link(source.get("url"))
            passages[source["id"]] = Source(source["id"], source["id"], None, [call], link)
    return list(passages.values())


def _chunk_rows(ids: list[int]) -> dict[int, tuple[str, str, bool]]:
    """Each chunk's document title, the start of its content and whether the content goes on past it, by id;
    a chunk that is gone is missing."""
    if not ids:
        return {}
    with connection.cursor() as cursor:
        cursor.execute(TOOL_CHUNKS_SQL, {"read": EXCERPT_READ_CHARS, "ids": ids})
        return {chunk: (title, content, cut) for chunk, title, content, cut in cursor.fetchall()}
