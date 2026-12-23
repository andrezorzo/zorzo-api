"""The ingest embeds in batches, so each call to the embedder stays short on a CPU-only VPS."""

import asyncio

from rag_core.ingest.pipeline import EMBED_BATCH_SIZE, embed_in_batches

TEXTS = 2 * EMBED_BATCH_SIZE + 3


class RecordingEmbedder:
    tag = "recording"

    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    async def embed(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(texts)
        return [[float(t.removeprefix("text-"))] for t in texts]


def test_embeds_in_batches_and_keeps_the_order() -> None:
    embedder = RecordingEmbedder()
    texts = [f"text-{i}" for i in range(TEXTS)]
    vectors = asyncio.run(embed_in_batches(embedder, texts))
    assert [len(c) for c in embedder.calls] == [EMBED_BATCH_SIZE, EMBED_BATCH_SIZE, 3]
    assert vectors == [[float(i)] for i in range(TEXTS)]


def test_embeds_nothing_for_no_text() -> None:
    embedder = RecordingEmbedder()
    assert asyncio.run(embed_in_batches(embedder, [])) == []
    assert embedder.calls == []
