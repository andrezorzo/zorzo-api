"""A short run's retrieval sweep (LLD "6.12 Eval run", "Short run", "Retrieval sweep"; F05-T31): the retrieval
layer alone (search and rerank, no eval judge) for every case with expected sources whose sources are all in
both versions, once on the active version and once on the candidate, through the run's own rerank chain. It
catches a changed or new document that pushes another document's chunks out of a case the short run didn't
choose, before the version goes live."""

import asyncio
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

import structlog
from structlog.contextvars import bound_contextvars

from rag_core.evals.datasets import Case, EvalSet, cases
from rag_core.evals.metrics import case_key, mean, reciprocal_rank
from rag_core.limits import Limits
from rag_core.ports import Embedder, EvalStore, Reranker, VectorStore
from rag_core.services import retrieval

log = structlog.get_logger()

# Digits a reciprocal rank drop is rounded to before the comparison, so a drop of exactly the limit (1.0 to
# 0.95) passes despite floating-point error.
DROP_DIGITS = 9
FUSED_ORDER = -1  # the level that answered when every rerank level failed: the search's fused order


class SweepPorts(Protocol):
    """What the sweep reads with: the run's wiring (`EvalWiring`) holds all of it."""

    @property
    def embedder(self) -> Embedder: ...
    @property
    def vectors(self) -> VectorStore: ...
    @property
    def rerankers(self) -> Sequence[Reranker]: ...
    @property
    def limits(self) -> Limits: ...
    @property
    def store(self) -> EvalStore: ...


@dataclass(frozen=True)
class SweepResult:
    """The sweep, as `eval_runs.metrics.sweep` stores it with its verdict: the active version compared, each
    language's mean reciprocal rank on both sides with its `n`, the cases that lost an expected source and the
    cases reranked at different levels (unmeasured)."""

    active_version: int
    languages: dict[str, dict[str, Any]]  # per language: `mrr_active`, `mrr_candidate`, `n`
    lost: list[dict[str, Any]]  # `{"case": "<dataset>/<id>", "sources": [...]}`, in the eval set's order
    unmeasured: list[str]  # `<dataset>/<id>`, in the eval set's order

    def stored(self, mrr_drop_max: float) -> dict[str, Any]:
        return {
            "active_version": self.active_version,
            "languages": self.languages,
            "lost": self.lost,
            "unmeasured": self.unmeasured,
            "passed": sweep_passed(self, mrr_drop_max),
        }


@dataclass(frozen=True)
class _Side:
    keys: list[str]  # the reranked hits' `doc_key`s, in rank order
    level: (
        int | None
    )  # the rerank level that answered (its index in the chain, or `FUSED_ORDER`); None: no hit


async def _ranked(case: Case, version: int, ports: SweepPorts) -> _Side:
    """The case's question searched and reranked on `version`, as the retrieval layer does, with the level of
    the rerank chain that answered: a failing level falls to the next, and last to the fused order. It mirrors
    `retrieval.rerank`'s fallback, which returns no level; keep the two in step."""
    assert case.question is not None
    limits = ports.limits
    hits = await retrieval.search(
        case.question, version, embedder=ports.embedder, store=ports.vectors, limits=limits, lang=case.lang
    )
    if not hits:
        return _Side([], None)
    ranked, level = hits[: limits.rerank_top_n], FUSED_ORDER
    for n, reranker in enumerate(ports.rerankers):
        try:
            ranked, level = (await reranker.rerank(case.question, hits))[: limits.rerank_top_n], n
            break
        except Exception as exc:
            # The type only: a hosted reranker's error text can repeat the request (the question, passages).
            log.warning("rerank_level_failed", level=type(reranker).__name__, error=type(exc).__name__)
    found = await ports.store.sources(version, [hit.id for hit in ranked])
    return _Side([found[hit.id].doc_key for hit in ranked if hit.id in found], level)


async def sweep(
    eval_set: EvalSet, active: int, candidate: int, ports: SweepPorts, langs: Collection[str]
) -> SweepResult:
    """Sweeps the eval set's cases with a question and expected sources, all of them in both versions, on the
    `active` version and on the `candidate`, per language of `langs` (the domain's)."""
    with_sources = [(name, case) for name, case in cases(eval_set) if case.question and case.expect.sources]
    keys = sorted({key for _, case in with_sources for key in case.expect.sources})
    in_active = await ports.store.document_langs(active, keys)
    in_candidate = await ports.store.document_langs(candidate, keys)
    swept = [
        (name, case)
        for name, case in with_sources
        if all(key in in_active and key in in_candidate for key in case.expect.sources)
    ]
    ranks: dict[str, tuple[list[float], list[float]]] = {lang: ([], []) for lang in langs}
    lost: list[dict[str, Any]] = []
    unmeasured: list[str] = []
    for name, case in swept:
        key = case_key(name, case.id)
        with bound_contextvars(case=key, sweep=True):
            # The two sides are independent: both versions are asked at once.
            before, after = await asyncio.gather(
                _ranked(case, active, ports), _ranked(case, candidate, ports)
            )
        if before.level is not None and after.level is not None and before.level != after.level:
            unmeasured.append(key)  # a paid level on one side, a local one on the other: not comparable
            continue
        expected = set(case.expect.sources)
        gone = sorted(s for s in expected if s in before.keys and s not in after.keys)
        if gone:
            lost.append({"case": key, "sources": gone})
        active_ranks, candidate_ranks = ranks.setdefault(case.lang, ([], []))
        active_ranks.append(reciprocal_rank(before.keys, expected))
        candidate_ranks.append(reciprocal_rank(after.keys, expected))
    languages = {
        lang: {"mrr_active": mean(a), "mrr_candidate": mean(c), "n": len(a)} for lang, (a, c) in ranks.items()
    }
    return SweepResult(active, languages, lost, unmeasured)


def sweep_passed(result: SweepResult, mrr_drop_max: float) -> bool:
    """No case lost an expected source, and no language's mean reciprocal rank dropped by more than
    `mrr_drop_max` (`SWEEP_MRR_DROP_MAX`). A language with no swept case compares nothing. Its unmeasured
    cases count toward the run's `EVAL_UNMEASURED_MAX`, which the run decides."""
    if result.lost:
        return False
    return all(
        round(m["mrr_active"] - m["mrr_candidate"], DROP_DIGITS) <= mrr_drop_max
        for m in result.languages.values()
        if m["mrr_active"] is not None and m["mrr_candidate"] is not None
    )
