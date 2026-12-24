"""F01 AC4: the retrieval service orders hits by the reranker and falls back to the fused order;
F02-T12 AC1: the excerpt a `retrieval` hit carries."""

import asyncio
import math
import random
import time
from collections.abc import Sequence
from dataclasses import replace

import pytest
from rag_core.adapters.run_budget import RunBudget
from rag_core.evals.runner import CollectingSink
from rag_core.events import Model, Stage
from rag_core.models_config import Entry, ModelsConfig, with_stage
from rag_core.models_config import Stage as ModelStage
from rag_core.ports import DocumentInfo, Reranker, SearchHit
from rag_core.services.gateway import RequestSpend
from rag_core.services.retrieval import RemoteRerank, rerank, retrieve, search
from rag_core.services.stream import EXCERPT_CHARS, EXCERPT_MARK, excerpt

from tests.fakes import agent
from tests.fakes.rerank import PAID_RERANK, WITH_PAID_RERANK, RerankRouter, rerank_gateway

LIMITS = agent.LIMITS.model_copy(update={"rerank_top_n": 3})
FUSED = [SearchHit(i, f"t{i}", f"c{i}", 1.0 / i) for i in range(1, 6)]
EQUIVALENCE_SEED = 2712
EQUIVALENCE_TEXTS = 2000
RANDOM_TEXT_MAX_CHARS = 400
# Letters, the whitespace `str.split` collapses (Unicode's too) and punctuation, for the random texts.
RANDOM_ALPHABET = "ab xyz\t\n\r\x0b\x0c\x1c\x1d\x1e\x1f\x85\u00a0\u2003\u3000.-/é"
RUN_BUDGET_USD = 1.0
SLOW_LEVEL_S = 2.0  # a local level slower than the time left before `answer`


class Embedder:
    tag = "t"

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [[1.0] for _ in texts]


class Store:
    def __init__(self) -> None:
        self.calls: list[tuple[str, int, int]] = []
        self.langs: list[str | None] = []

    async def active_corpus(self) -> None:
        return None

    async def documents(self, version: int) -> list[DocumentInfo]:
        return []  # no tool reads it here

    async def document_chunks(self, version: int, doc_key: str) -> list[SearchHit]:
        return []

    async def search(
        self,
        vector: list[float],
        text: str,
        k: int,
        version: int,
        kinds: Sequence[str] | None = None,
        lang: str | None = None,
    ) -> list[SearchHit]:
        self.calls.append((text, k, version))
        self.langs.append(lang)
        return FUSED


class Reverse:
    name = "reverse"

    def warm(self) -> None:
        pass

    async def rerank(self, query: str, hits: list[SearchHit]) -> list[SearchHit]:
        return [SearchHit(h.id, h.title, h.content, float(n)) for n, h in enumerate(reversed(hits))]


class Broken:
    name = "broken"

    def warm(self) -> None:
        pass

    async def rerank(self, query: str, hits: list[SearchHit]) -> list[SearchHit]:
        raise RuntimeError("model missing")


async def test_orders_hits_by_the_reranker() -> None:
    store = Store()
    fused = await search("q", 7, embedder=Embedder(), store=store, limits=LIMITS)
    hits = await rerank("q", fused, rerankers=[Reverse()], limits=LIMITS)
    assert [h.id for h in hits] == [5, 4, 3]
    assert store.calls == [("q", 20, 7)]


async def test_falls_back_to_fused_order_when_the_reranker_fails() -> None:
    fused = await search("q", 7, embedder=Embedder(), store=Store(), limits=LIMITS)
    hits = await rerank("q", fused, rerankers=[Broken()], limits=LIMITS)
    assert [h.id for h in hits] == [1, 2, 3]


async def test_the_questions_language_reaches_the_store() -> None:
    store = Store()
    await search("q", 7, embedder=Embedder(), store=store, limits=LIMITS)
    await search("q", 7, embedder=Embedder(), store=store, limits=LIMITS, lang="pt")
    await retrieve("q", 7, CollectingSink(), Embedder(), store, [Reverse()], LIMITS, lang="en")
    assert store.langs == [None, "pt", "en"]


# -- F05-T33: the remote level ahead of the local ones (ADR 0022) -------------------------------------------


def remote_level(router: RerankRouter, config: ModelsConfig = WITH_PAID_RERANK) -> RemoteRerank:
    gateway = rerank_gateway(router, RunBudget(RUN_BUDGET_USD, "EVAL_RUN_BUDGET_USD"), config)
    return RemoteRerank(gateway, RequestSpend(LIMITS.request_cost_cap_usd), math.inf)


def rerank_models(sink: CollectingSink) -> list[Model]:
    """The `model` events sent while the `rerank` stage was open."""
    inside, found = False, []
    for _, event in sink.events:
        if isinstance(event, Stage) and event.name == "rerank":
            inside = event.status == "start"
        elif isinstance(event, Model) and inside:
            found.append(event)
    return found


async def test_the_remote_level_ranks_first_and_names_itself_on_the_rerank_span() -> None:
    sink, recorded = CollectingSink(), list[Model]()
    remote = remote_level(RerankRouter())
    hits = await retrieve(
        "q", 7, sink, Embedder(), Store(), [Broken()], LIMITS, remote=remote, on_model=recorded.append
    )
    assert [h.id for h in hits] == [5, 4, 3]
    [event] = recorded
    assert (event.stage, event.provider, event.model, event.fallback_reason) == (
        "rerank",
        "openrouter",
        PAID_RERANK.model,
        None,
    )
    assert event.cost_usd > 0 and event.cost_usd == pytest.approx(remote.spend.spent)
    assert (event.tokens_in, event.tokens_out) == (0, 0)


async def test_the_remote_levels_event_goes_to_the_sink_inside_the_rerank_stage_with_no_context() -> None:
    sink = CollectingSink()
    await retrieve("q", 7, sink, Embedder(), Store(), [], LIMITS, remote=remote_level(RerankRouter()))
    assert [e.model for e in rerank_models(sink)] == [PAID_RERANK.model]


async def test_the_local_level_ranks_when_the_remote_fails_with_the_remotes_reason() -> None:
    sink = CollectingSink()
    remote = remote_level(RerankRouter(TimeoutError()))
    hits = await retrieve("q", 7, sink, Embedder(), Store(), [Reverse()], LIMITS, remote=remote)
    assert [h.id for h in hits] == [5, 4, 3]
    [event] = rerank_models(sink)
    assert (event.provider, event.model, event.cost_usd, event.fallback_reason) == (
        "local",
        "reverse",
        0.0,
        "timeout",
    )


async def test_with_no_level_answering_the_fused_order_and_no_model_event() -> None:
    sink = CollectingSink()
    remote = remote_level(RerankRouter(TimeoutError()))
    hits = await retrieve("q", 7, sink, Embedder(), Store(), [Broken()], LIMITS, remote=remote)
    assert [h.id for h in hits] == [1, 2, 3]
    assert rerank_models(sink) == []


class Slow:
    name = "slow"

    def warm(self) -> None:
        pass

    async def rerank(self, query: str, hits: list[SearchHit]) -> list[SearchHit]:
        await asyncio.sleep(SLOW_LEVEL_S)
        return list(reversed(hits))


@pytest.mark.parametrize(("level", "left_s"), [(Reverse(), -1.0), (Slow(), 0.1)])
async def test_the_local_level_runs_within_the_remote_levels_deadline(level: Reranker, left_s: float) -> None:
    # Plan item 12: in the agent's `retrieve` the local level ranks only with time left before `answer`;
    # past it, the fused order stands and the answer keeps its reserve.
    deadline_at = asyncio.get_running_loop().time() + left_s
    remote = replace(remote_level(RerankRouter(TimeoutError())), deadline_at=deadline_at)
    sink = CollectingSink()
    started = time.monotonic()
    hits = await retrieve("q", 7, sink, Embedder(), Store(), [level], LIMITS, remote=remote)
    assert time.monotonic() - started < SLOW_LEVEL_S
    assert [h.id for h in hits] == [1, 2, 3]
    assert rerank_models(sink) == []


@pytest.mark.parametrize("chain", [[], None])
async def test_without_a_remote_level_no_gateway_call(chain: list[Entry] | None) -> None:
    router = RerankRouter()
    config = WITH_PAID_RERANK
    if chain is not None:
        config = with_stage(WITH_PAID_RERANK, "rerank", ModelStage(max_tokens=1, chain=chain))
    remote = None if chain is None else remote_level(router, config)  # search-only passes none
    sink = CollectingSink()
    await retrieve("q", 7, sink, Embedder(), Store(), [Reverse()], LIMITS, remote=remote)
    assert router.reranks == 0
    [event] = rerank_models(sink)
    assert (event.provider, event.model, event.fallback_reason) == ("local", "reverse", None)


# -- F02-T12 AC1: the excerpt -------------------------------------------------------------------------------


def test_a_long_passages_excerpt_ends_at_a_word_with_the_mark() -> None:
    words = ["word"] * EXCERPT_CHARS  # far longer than the limit
    text = " ".join(words)
    cut = excerpt(text)
    assert len(cut) <= EXCERPT_CHARS
    assert cut.endswith(f"word{EXCERPT_MARK}")  # cut after a whole word, never inside one
    assert text.startswith(cut.removesuffix(EXCERPT_MARK))
    assert len(cut) > EXCERPT_CHARS - len(EXCERPT_MARK) - len(" word")  # at the last space that fits


def test_a_short_passages_excerpt_is_the_whole_text_whitespace_collapsed() -> None:
    assert excerpt("  On AWS he used\n\nLambda,\t SQS  and S3. ") == "On AWS he used Lambda, SQS and S3."


def test_a_text_of_exactly_the_limit_is_whole() -> None:
    text = "a" * (EXCERPT_CHARS - 2) + " b"
    assert excerpt(text) == text


def test_a_first_word_longer_than_the_limit_is_cut_inside_it() -> None:
    url = "https://example.com/" + "x" * EXCERPT_CHARS
    cut = excerpt(f"{url} and more")
    assert cut == url[: EXCERPT_CHARS - len(EXCERPT_MARK)] + EXCERPT_MARK


def _excerpt_by_the_full_split(text: str) -> str:
    """`excerpt` as F02-T12 wrote it, splitting the whole text: the reference the bounded one must equal."""
    flat = " ".join(text.split())
    if len(flat) <= EXCERPT_CHARS:
        return flat
    room = EXCERPT_CHARS - len(EXCERPT_MARK)
    space = flat.rfind(" ", 0, room + 1)
    return flat[: space if space > 0 else room] + EXCERPT_MARK


def _random_texts() -> list[str]:
    rng = random.Random(EQUIVALENCE_SEED)
    return [
        "".join(rng.choices(RANDOM_ALPHABET, k=rng.randint(0, RANDOM_TEXT_MAX_CHARS)))
        for _ in range(EQUIVALENCE_TEXTS)
    ]


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   \n\t ",
        "a" * EXCERPT_CHARS,
        "a" * (EXCERPT_CHARS - 2) + " b",
        "a" * (EXCERPT_CHARS + 1),
        "x" * (EXCERPT_CHARS * 3) + " tail",
        "word  \n\t " * EXCERPT_CHARS,
        "a" * (EXCERPT_CHARS - len(EXCERPT_MARK)) + " rest of it",  # a space right at the cut
        "a" * (EXCERPT_CHARS - len(EXCERPT_MARK) - 1) + " rest of it",
        " " + "a" * (EXCERPT_CHARS - len(EXCERPT_MARK)) + " b c d",
    ],
)
def test_the_bounded_excerpt_matches_the_full_split_on_its_edges(text: str) -> None:
    # F02-T27 (F02-T12's nit): `excerpt` reads words only until the cut is known, with the same output.
    assert excerpt(text) == _excerpt_by_the_full_split(text)


def test_the_bounded_excerpt_matches_the_full_split() -> None:
    for text in _random_texts():
        assert excerpt(text) == _excerpt_by_the_full_split(text), repr(text)
