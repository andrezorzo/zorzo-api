"""F01-T08 AC3: the closest example question, by embedding similarity, in the run's language."""

import asyncio

import pytest
from rag_core.adapters.fake_embedder import HashEmbedder
from rag_core.domain import Example
from rag_core.services.suggestion import Suggestions

EXAMPLES = [
    Example(id="en-aws", lang="en", text="Which AWS services has he used in production?"),
    Example(id="en-site", lang="en", text="How does this site check its answers against sources?"),
    Example(id="pt-aws", lang="pt", text="Quais serviços da AWS ele já usou em produção?"),
    Example(id="pt-site", lang="pt", text="Como este site confere as respostas nas fontes?"),
]

HANG_S = 60  # far past the test: only the timeout's cancel ends it
CUT_S = 0.05


def far() -> float:
    return asyncio.get_running_loop().time() + 5


async def test_the_suggestion_is_in_the_runs_language() -> None:
    suggestions = Suggestions(EXAMPLES, HashEmbedder())
    question = "Quais serviços da AWS ele usou?"
    assert await suggestions.closest(question, "pt", far()) == "pt-aws"
    assert await suggestions.closest("Which AWS services did he use?", "en", far()) == "en-aws"
    # The same question asked for the other language gets that language's closest example.
    assert await suggestions.closest(question, "en", far()) == "en-aws"
    assert await suggestions.closest("How does the site check answers?", "pt", far()) == "pt-site"


async def test_a_vector_the_run_already_has_is_not_embedded_again() -> None:
    embedder = HashEmbedder()
    suggestions = Suggestions(EXAMPLES, embedder)
    await suggestions.warm()
    [vector] = await embedder.embed(["Quais serviços da AWS ele usou?"])
    asked: list[list[str]] = []
    real = embedder.embed

    async def counting(texts: list[str]) -> list[list[float]]:
        asked.append(texts)
        return await real(texts)

    embedder.embed = counting  # type: ignore[method-assign]
    assert await suggestions.closest("ignored", "pt", far(), vector=vector) == "pt-aws"
    assert asked == []


async def test_a_language_with_no_examples_has_no_suggestion() -> None:
    assert await Suggestions(EXAMPLES, HashEmbedder()).closest("q", "fr", far()) is None


async def test_ties_go_to_the_example_first_in_the_file() -> None:
    twins = [Example(id="a", lang="en", text="same words"), Example(id="b", lang="en", text="same words")]
    assert await Suggestions(twins, HashEmbedder()).closest("same words", "en", far()) == "a"


class Flaky:
    tag = "flaky"

    def __init__(self) -> None:
        self.fail = True
        self.inner = HashEmbedder()

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if self.fail:
            raise RuntimeError("embedder down")
        return await self.inner.embed(texts)


async def test_a_failed_warm_up_is_retried_on_first_use() -> None:
    embedder = Flaky()
    suggestions = Suggestions(EXAMPLES, embedder)
    with pytest.raises(RuntimeError):
        await suggestions.warm()
    embedder.fail = False
    assert await suggestions.closest("Which AWS services?", "en", far()) == "en-aws"


class Hanging:
    tag = "hanging"

    def __init__(self) -> None:
        self.hang = True
        self.inner = HashEmbedder()

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if self.hang:
            await asyncio.sleep(HANG_S)
        return await self.inner.embed(texts)


async def test_a_warm_up_cut_by_a_timeout_is_retried_on_first_use() -> None:
    embedder = Hanging()
    suggestions = Suggestions(EXAMPLES, embedder)
    with pytest.raises(TimeoutError):
        async with asyncio.timeout(CUT_S):
            await suggestions.warm()
    embedder.hang = False
    assert await suggestions.closest("Which AWS services?", "en", far()) == "en-aws"


async def test_concurrent_calls_embed_the_examples_once() -> None:
    embedder = HashEmbedder()
    suggestions = Suggestions(EXAMPLES, embedder)
    batches: list[int] = []
    real = embedder.embed

    async def slow(texts: list[str]) -> list[list[float]]:
        batches.append(len(texts))
        await asyncio.sleep(0.01)  # the others reach `warm` while this embeds
        return await real(texts)

    embedder.embed = slow  # type: ignore[method-assign]
    await asyncio.gather(*(suggestions.warm() for _ in range(5)))
    assert batches == [len(EXAMPLES)]
