"""The documents of a corpus version, read once for the tools whose values list them."""

import asyncio
from collections.abc import Sequence

from rag_core.ports import DocumentInfo, VectorStore


class VersionDocuments:
    """`store.documents` of the latest version asked, kept: a version's documents never change, so the tools
    whose values list them (`get_document`, `search_corpus`) share one read per version, and callers that miss
    it together wait for that read. A failed read is not kept. `list_projects` still reads on each call, so a
    store failure ends it `unavailable`."""

    def __init__(self, store: VectorStore) -> None:
        self._store = store
        self._kept: tuple[int, tuple[DocumentInfo, ...]] | None = None
        self._reading = asyncio.Lock()

    async def __call__(self, corpus_version: int) -> Sequence[DocumentInfo]:
        kept = self._kept
        if kept is not None and kept[0] == corpus_version:
            return kept[1]
        async with self._reading:
            kept = self._kept
            if kept is None or kept[0] != corpus_version:
                kept = (corpus_version, tuple(await self._store.documents(corpus_version)))
                self._kept = kept
            return kept[1]
