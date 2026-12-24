"""Retrieval (ADR 0001, ADR 0022): hybrid search over one corpus version, then the rerank levels: the remote
one (the gateway's `rerank` stage), the local ones, then the fused order (LLD "6.3 Agent run", "Rerank")."""

import asyncio
from collections.abc import Callable, MutableMapping, Sequence
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

import structlog

from rag_core.events import Model, StageName
from rag_core.limits import Limits
from rag_core.ports import Embedder, Reranker, SearchHit, TraceSink, VectorStore
from rag_core.services.stream import stage
from rag_core.services.trace import RERANK_STEP
from rag_core.tools import Search

if TYPE_CHECKING:  # the gateway imports the models config, which loads the domain, which imports this module
    from rag_core.services.gateway import ModelGateway, RequestSpend

log = structlog.get_logger()

LOCAL_PROVIDER = "local"  # a local level's provider on its `model` event and span


@dataclass(frozen=True)
class RemoteRerank:
    """The remote rerank level: the gateway's `rerank` stage under the request's spend and deadline (loop
    time). Only the agent's `retrieve` and the eval run's retrieval layer pass one."""

    gateway: "ModelGateway"
    spend: "RequestSpend"
    deadline_at: float


async def search(
    question: str,
    version: int,
    *,
    embedder: Embedder,
    store: VectorStore,
    limits: Limits,
    kinds: Sequence[str] | None = None,
    vectors: MutableMapping[str, list[float]] | None = None,
    lang: str | None = None,
) -> list[SearchHit]:
    """`vectors`, when given, holds the texts embedded so far: the question's is read from it or added.
    `lang`, the question's language when known, picks the version kept of a mirrored document."""
    vector = vectors.get(question) if vectors is not None else None
    if vector is None:
        [vector] = await embedder.embed([question])
        if vectors is not None:
            vectors[question] = vector
    return await store.search(vector, question, limits.retrieval_top_k, version, kinds, lang)


async def rerank(
    question: str,
    hits: list[SearchHit],
    *,
    rerankers: Sequence[Reranker],
    limits: Limits,
    remote: RemoteRerank | None = None,
    on_model: Callable[[Model], None] | None = None,
    sink: TraceSink | None = None,
) -> list[SearchHit]:
    """The best `rerank_top_n`: the remote level when given and its chain has entries, then the local
    levels, then the fused order. The level that ranked sends one `model` event, to `on_model` (the agent's
    `record_model`) or else to `sink`; the fused order sends none."""
    from rag_core.services.gateway import ModelsUnavailableError  # at call time: see the imports

    if not hits:
        return []

    def ranked_by(event: Model, ranked: list[SearchHit]) -> list[SearchHit]:
        if on_model is not None:
            on_model(event)
        elif sink is not None:
            sink.record(event)
        return ranked[: limits.rerank_top_n]

    reason: str | None = None  # why the remote level didn't answer, when it was tried
    if remote is not None and remote.gateway.config.stage("rerank").chain:
        try:
            result = await remote.gateway.rerank(
                question, [h.content for h in hits], deadline_at=remote.deadline_at, spend=remote.spend
            )
        except ModelsUnavailableError as exc:
            reason = exc.reason
            log.warning("rerank_level_failed", level="remote", reason=reason)
        except Exception as exc:
            # The type only: a hosted reranker's error text can repeat the request (the question, passages).
            log.warning("rerank_level_failed", level="remote", error=type(exc).__name__)
        else:
            scored = [replace(h, score=s) for h, s in zip(hits, result.scores, strict=True)]
            event = Model(
                stage=RERANK_STEP,
                model=result.model,
                provider=result.provider,
                cost_usd=result.cost_usd,
                fallback_reason=result.fallback_reason,
            )
            return ranked_by(event, sorted(scored, key=lambda h: h.score, reverse=True))
    # With a remote level (the agent's `retrieve`), a local one ranks only within its deadline, the steps'
    # before `answer`, so the answer keeps its reserve; past it, the fused order stands (F05-T33's plan,
    # item 12).
    local_deadline = remote.deadline_at if remote is not None else None
    for level in rerankers:
        if local_deadline is not None and asyncio.get_running_loop().time() >= local_deadline:
            log.warning("rerank_level_skipped", level=type(level).__name__, why="out_of_time")
            break
        try:
            async with asyncio.timeout_at(local_deadline):
                ranked = await level.rerank(question, hits)
        except Exception as exc:
            log.warning("rerank_level_failed", level=type(level).__name__, error=type(exc).__name__)
            continue
        event = Model(stage=RERANK_STEP, model=level.name, provider=LOCAL_PROVIDER, fallback_reason=reason)
        return ranked_by(event, ranked)
    return hits[: limits.rerank_top_n]


async def retrieve(
    question: str,
    corpus_version: int,
    sink: TraceSink | None,
    embedder: Embedder,
    store: VectorStore,
    rerankers: Sequence[Reranker],
    limits: Limits,
    kinds: Sequence[str] | None = None,
    vectors: MutableMapping[str, list[float]] | None = None,
    lang: str | None = None,
    remote: RemoteRerank | None = None,
    on_model: Callable[[Model], None] | None = None,
) -> list[SearchHit]:
    """Search, then rerank; with a `sink`, each as a step of its stream, the rerank level's `model` event
    inside the `rerank` step (to `on_model` when given)."""
    with _stage(sink, "retrieve"):
        hits = await search(
            question,
            corpus_version,
            embedder=embedder,
            store=store,
            limits=limits,
            kinds=kinds,
            vectors=vectors,
            lang=lang,
        )
    with _stage(sink, RERANK_STEP):
        return await rerank(
            question, hits, rerankers=rerankers, limits=limits, remote=remote, on_model=on_model, sink=sink
        )


def pipeline(embedder: Embedder, store: VectorStore, rerankers: Sequence[Reranker], limits: Limits) -> Search:
    """The search and rerank of a question with `kinds` and a language, sending no stream event: what a tool
    reads the corpus with (`ToolPorts.search`, LLD "6.5 Tools"). `rerankers` are the local levels only."""

    async def run(
        question: str,
        corpus_version: int,
        kinds: Sequence[str] | None,
        lang: str | None,
        vectors: MutableMapping[str, list[float]] | None = None,
    ) -> list[SearchHit]:
        return await retrieve(
            question,
            corpus_version,
            sink=None,
            embedder=embedder,
            store=store,
            rerankers=rerankers,
            limits=limits,
            kinds=kinds,
            vectors=vectors,
            lang=lang,
        )

    return run


def _stage(sink: TraceSink | None, name: StageName) -> AbstractContextManager[None]:
    return nullcontext() if sink is None else stage(sink, name)
