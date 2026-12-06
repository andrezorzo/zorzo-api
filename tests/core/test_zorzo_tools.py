"""F04-T02 AC2 (unit): a tool never widens what an intent reads. No zorzo intent declares both document kinds
and `search_corpus`, so only a fake intent scope shows it."""

from collections.abc import MutableMapping, Sequence
from typing import Any

from domain_zorzo.tools.search_corpus import SearchCorpus
from rag_core.domain import load_domain
from rag_core.limits import load_limits
from rag_core.ports import SearchHit
from rag_core.tools import ToolPorts, ToolScope

from tests.conftest import ROOT

ZORZO = load_domain("zorzo")
HIT = SearchHit(1, "FAQ", "An answer.", 1.0)


class RecordingSearch:
    def __init__(self) -> None:
        self.kinds: list[Sequence[str] | None] = []

    async def __call__(
        self,
        question: str,
        corpus_version: int,
        kinds: Sequence[str] | None,
        lang: str | None,
        vectors: MutableMapping[str, list[float]] | None = None,
    ) -> list[SearchHit]:
        self.kinds.append(kinds)
        return [HIT]


def search_corpus(search: RecordingSearch) -> SearchCorpus:
    limits = load_limits(ROOT / "config/limits.yaml")
    unused: Any = None  # search_corpus reads no store
    ports = ToolPorts(
        store=unused, limits=limits, search=search, document_kinds=ZORZO.document_kinds, contact=()
    )
    return SearchCorpus(ports)


async def test_search_corpus_with_a_kind_the_intent_doesnt_read_returns_nothing() -> None:
    search = RecordingSearch()
    tool = search_corpus(search)
    scope = ToolScope(corpus_version=1, question="What does he charge?", language="en", kinds=("faq",))
    outside = await tool.run("resume", scope)
    assert (list(outside.passages), list(outside.records), search.kinds) == ([], [], [])
    inside = await tool.run("faq", scope)
    assert list(inside.passages) == [HIT] and search.kinds == [["faq"]]
    assert list((await tool.run(None, scope)).passages) == [HIT] and search.kinds[-1] == ["faq"]
