"""F04-T02 AC2 (unit): a tool never widens what an intent reads. No zorzo intent declares both document kinds
and `search_corpus`, so only a fake intent scope shows it."""

import asyncio
from collections.abc import MutableMapping, Sequence
from typing import Any, cast

import pytest
from domain_zorzo.tools import build_tools
from domain_zorzo.tools.documents import VersionDocuments
from domain_zorzo.tools.list_projects import ListProjects
from domain_zorzo.tools.search_corpus import SearchCorpus
from rag_core.domain import load_domain
from rag_core.limits import load_limits
from rag_core.ports import DocumentInfo, SearchHit, StoreUnavailableError
from rag_core.tools import ToolPorts, ToolScope

from tests.conftest import ROOT

ZORZO = load_domain("zorzo")
HIT = SearchHit(1, "FAQ", "An answer.", 1.0)
VERSION = 1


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


class FakeStore:
    """A store whose version holds one document of each kind it is given."""

    def __init__(self, kinds: Sequence[str]) -> None:
        self.kinds = kinds

    async def documents(self, version: int) -> list[DocumentInfo]:
        return [DocumentInfo(f"{kind}-en", kind.title(), kind, "en") for kind in self.kinds]


def search_corpus(search: RecordingSearch, kinds: Sequence[str] = ()) -> SearchCorpus:
    limits = load_limits(ROOT / "config/limits.yaml")
    store: Any = FakeStore(kinds)
    ports = ToolPorts(
        store=store, limits=limits, search=search, document_kinds=ZORZO.document_kinds, contact=()
    )
    return SearchCorpus(ports, VersionDocuments(store))


async def test_search_corpus_offers_every_kind_when_the_version_holds_them_all() -> None:
    held = ["post", "site_doc", "project_doc", "repo", "faq", "narrative", "resume"]  # not the domain's order
    choices = await search_corpus(RecordingSearch(), held).choices(VERSION)
    assert [(c.value, c.label) for c in choices] == [
        ("resume", "his résumé"),
        ("narrative", "his career narrative"),
        ("faq", "answers about rates, availability, visa, time zone and working hours"),
        ("repo", "his code repositories"),
        ("project_doc", "documents about his projects"),
        ("site_doc", "other pages about this site"),
        ("post", "posts about how this site, its code and its AI agent work, also on its blog"),
    ]


async def test_search_corpus_with_a_kind_the_intent_doesnt_read_returns_nothing() -> None:
    search = RecordingSearch()
    tool = search_corpus(search)
    scope = ToolScope(corpus_version=VERSION, question="What does he charge?", language="en", kinds=("faq",))
    outside = await tool.run("resume", scope)
    assert (list(outside.passages), list(outside.records), search.kinds) == ([], [], [])
    inside = await tool.run("faq", scope)
    assert list(inside.passages) == [HIT] and search.kinds == [["faq"]]
    assert list((await tool.run(None, scope)).passages) == [HIT] and search.kinds[-1] == ["faq"]


async def test_search_corpus_offers_only_the_kinds_the_version_holds_in_the_domains_order() -> None:
    held = ["post", "faq", "not_a_kind_of_the_domain"]  # a kind the domain doesn't declare is never offered
    choices = await search_corpus(RecordingSearch(), held).choices(VERSION)
    assert [c.value for c in choices] == ["faq", "post"]


class CountingStore(FakeStore):
    """A `FakeStore` counting its `documents` reads; the first `failures` reads fail."""

    def __init__(self, kinds: Sequence[str], failures: int = 0) -> None:
        super().__init__(kinds)
        self.reads = 0
        self.failures = failures

    async def documents(self, version: int) -> list[DocumentInfo]:
        self.reads += 1
        if self.reads <= self.failures:
            raise StoreUnavailableError("down")
        return await super().documents(version)


async def test_the_tools_that_list_documents_share_one_read_per_version() -> None:
    """F02-T28: `get_document`'s and `search_corpus`'s values read the version's documents once; a failed
    read is not kept, and a new version is read again. `list_projects` reads on each call."""
    store = CountingStore(["faq", "resume"], failures=1)
    limits = load_limits(ROOT / "config/limits.yaml")
    ports = ToolPorts(
        store=cast(Any, store),
        limits=limits,
        search=RecordingSearch(),
        document_kinds=ZORZO.document_kinds,
        contact=(),
    )
    tools = {tool.name: tool for tool in build_tools(ports)}
    scope = ToolScope(corpus_version=VERSION, question="What has he built?", language="en")
    with pytest.raises(StoreUnavailableError):
        await tools["get_document"].choices(VERSION)
    await asyncio.gather(tools["get_document"].choices(VERSION), tools["search_corpus"].choices(VERSION))
    assert store.reads == 2
    await tools["list_projects"].run(None, scope)
    assert store.reads == 3
    await tools["search_corpus"].choices(VERSION + 1)
    assert store.reads == 4


def test_the_list_projects_description_names_the_four_statuses() -> None:
    # F02-T27 (F04-T02's nit): built from `ProjectStatus`, the same text the model has always read.
    assert ListProjects.description == (
        "Lists his projects, each with its status (active, maintained, paused or archived) and its link. Use "
        "it for a question about his projects as a whole."
    )
