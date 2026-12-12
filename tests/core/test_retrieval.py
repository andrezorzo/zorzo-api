"""F01 AC4: the retrieval service orders hits by the reranker and falls back to the fused order;
F02-T12 AC1: the excerpt a `retrieval` hit carries."""

import random
from collections.abc import Sequence
from pathlib import Path

import pytest
from rag_core.evals.runner import CollectingSink
from rag_core.limits import load_limits
from rag_core.ports import DocumentInfo, SearchHit
from rag_core.services.retrieval import rerank, retrieve, search
from rag_core.services.stream import EXCERPT_CHARS, EXCERPT_MARK, excerpt

LIMITS = load_limits(Path(__file__).resolve().parents[2] / "config/limits.yaml").model_copy(
    update={"rerank_top_n": 3}
)
FUSED = [SearchHit(i, f"t{i}", f"c{i}", 1.0 / i) for i in range(1, 6)]
EQUIVALENCE_SEED = 2712
EQUIVALENCE_TEXTS = 2000
RANDOM_TEXT_MAX_CHARS = 400
# Letters, the whitespace `str.split` collapses (Unicode's too) and punctuation, for the random texts.
RANDOM_ALPHABET = "ab xyz\t\n\r\x0b\x0c\x1c\x1d\x1e\x1f\x85\u00a0\u2003\u3000.-/é"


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
    def warm(self) -> None:
        pass

    async def rerank(self, query: str, hits: list[SearchHit]) -> list[SearchHit]:
        return [SearchHit(h.id, h.title, h.content, float(n)) for n, h in enumerate(reversed(hits))]


class Broken:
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
