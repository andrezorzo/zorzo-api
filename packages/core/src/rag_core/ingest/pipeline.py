"""Ingest run and activation (LLD "6.1 Corpus version")."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import structlog

from rag_core.domain import DomainConfig, Example
from rag_core.evals.datasets import EvalSet, NightlySubset
from rag_core.evals.scope import Baseline, Fingerprints, choose_scope, missing_cases, read_baseline
from rag_core.ingest import gate, publish
from rag_core.ingest.chunking import ChunkDraft, split
from rag_core.limits import Limits
from rag_core.ports import (
    ChunkRow,
    CorpusStore,
    DataPublisher,
    DocumentRow,
    Embedder,
    Finding,
    LinkedRun,
    SecretScanner,
)

log = structlog.get_logger()

# Texts per embedding call: on the VPS's CPU-only Ollama one call over the whole corpus outlasted the
# embedder's timeout (rag_core.adapters.ollama.TIMEOUT_S), so each call takes a bounded batch.
EMBED_BATCH_SIZE = 16


@dataclass(frozen=True)
class Summary:
    version: int
    status: str
    # Counts of what the run wrote; None when it wrote no chunks (a rejection, an activation alone).
    documents: int | None = None
    chunks: int | None = None
    embedded: int | None = None
    copied: int | None = None


class IngestRejectedError(Exception):
    def __init__(self, summary: Summary, problems: list[Finding]) -> None:
        self.summary = summary
        self.problems = problems
        super().__init__(f"corpus version {summary.version} rejected: {len(problems)} problem(s)")


class PublishError(Exception):
    """The version went live but its brain and corpus data weren't published."""

    def __init__(self, version: int) -> None:
        self.version = version
        super().__init__(f"corpus version {version} is active but its data wasn't published")


class ActivationRefusedError(Exception):
    pass


async def run_ingest(
    source: Path,
    *,
    store: CorpusStore,
    embedder: Embedder,
    scanner: SecretScanner,
    domain: DomainConfig,
    limits: Limits,
) -> Summary:
    """Write a new candidate version from `source`; nothing is embedded or written unless the gate passes.

    A run that stops for any reason tries to reject its candidate, so it can't be activated; a failed reject
    is logged, and that candidate needs a manual check.
    """
    version = await store.create_candidate(embedder.tag)
    try:
        return await _fill_candidate(version, source, store, embedder, scanner, domain, limits)
    except BaseException as exc:  # rejected, failed or cancelled: the original error is what the caller sees
        if isinstance(exc, IngestRejectedError):
            # Logged before the reject, so the owner learns what to fix even if the reject fails.
            for problem in exc.problems:
                log.error("ingest_rejected", file=problem.file, rule=problem.rule)
        try:
            await store.reject(version)
        except Exception as reject_error:
            if isinstance(exc, IngestRejectedError):
                log.error("reject_failed", version=version)  # the traceback comes from the caller's log
                # Its summary would claim a status the database may not have.
                raise reject_error from exc
            log.exception("reject_failed", version=version)
        raise


async def _fill_candidate(
    version: int,
    source: Path,
    store: CorpusStore,
    embedder: Embedder,
    scanner: SecretScanner,
    domain: DomainConfig,
    limits: Limits,
) -> Summary:
    documents, problems = await gate.check(source, scanner, domain)
    if not documents and not problems:
        problems = [Finding(str(source), "no documents")]
    if problems:
        raise IngestRejectedError(Summary(version, "rejected"), problems)

    doc_rows: list[DocumentRow] = []
    drafts: list[tuple[str, ChunkDraft]] = []
    for doc in documents:
        meta = doc.meta
        doc_rows.append(
            DocumentRow(
                doc_key=meta.doc_key,
                title=meta.title,
                kind=meta.kind,
                lang=meta.lang,
                authority=meta.authority,
                source_url=str(meta.source_url) if meta.source_url else None,
                updated=meta.updated.isoformat() if meta.updated else None,
                hash=doc.hash,
                status=meta.status,
            )
        )
        drafts.extend(
            (meta.doc_key, d) for d in split(meta, doc.body, limits.chunk_tokens, limits.chunk_overlap)
        )

    # Identical sections of one document are one chunk.
    drafts = list({d.hash: (key, d) for key, d in drafts}.values())
    reusable = await store.reusable_embeddings([d.hash for _, d in drafts], embedder.tag)
    missing = [d for _, d in drafts if d.hash not in reusable]
    # The heading path goes into the embedded text: it carries the section's context.
    vectors = await embed_in_batches(embedder, [f"{d.heading_path}\n{d.content}" for d in missing])
    fresh = {d.hash: v for d, v in zip(missing, vectors, strict=True)}
    chunk_rows = [
        ChunkRow(key, d.heading_path, d.content, d.tokens, d.hash, reusable.get(d.hash) or fresh[d.hash])
        for key, d in drafts
    ]
    await store.write(version, doc_rows, chunk_rows)
    return Summary(
        version, "candidate", len(doc_rows), len(chunk_rows), len(missing), len(drafts) - len(missing)
    )


async def embed_in_batches(embedder: Embedder, texts: list[str]) -> list[list[float]]:
    """Embed `texts` in calls of at most EMBED_BATCH_SIZE, in order; no call for no text."""
    vectors: list[list[float]] = []
    for start in range(0, len(texts), EMBED_BATCH_SIZE):
        vectors.extend(await embedder.embed(texts[start : start + EMBED_BATCH_SIZE]))
    return vectors


async def publish_active(
    version: int, *, store: CorpusStore, publisher: DataPublisher, examples: list[Example]
) -> str:
    """Publish the brain and corpus data of an active version; returns the published folder.

    Any failure raises PublishError: the version is live, its data not yet published.
    """
    try:
        tag = await store.embed_model_tag(version)
        if tag is None:
            raise LookupError(f"corpus version {version} does not exist")
        folder, files, manifest = publish.build(version, tag, await store.published_chunks(version), examples)
        await publisher.publish(folder, files, manifest)
    except Exception as exc:
        raise PublishError(version) from exc
    return folder


SHORT: Final = "short"  # a linked short run (LLD "6.12 Eval run", "Short run"; F05-T31)


@dataclass(frozen=True)
class ActivationGate:
    """What a gated activation compares the linked run with (LLD "6.1 Corpus version")."""

    live_config_version: str  # the `model_config_version` the API will serve
    judge_agreement_min: float  # `JUDGE_AGREEMENT_MIN`
    eval_set_version: str  # the repository's eval set version, as the eval command computes it
    # What the scope rule of a linked short run needs (F05-T31): the repository's eval set, its base set (the
    # nightly subset), its fingerprints and `SHORT_RUN_MAX_DOCUMENTS`.
    eval_set: EvalSet
    base_set: NightlySubset
    fingerprints: Fingerprints
    max_documents: int


@dataclass(frozen=True)
class ShortRunFacts:
    """What the database holds that a linked short run is checked against, read at activation: the
    candidate's documents (`doc_key` to hash) and embedding model, the version active now (`Baseline`) and the
    cases the short run asked."""

    candidate_documents: Mapping[str, str]
    candidate_tag: str
    baseline: Baseline | None
    asked: frozenset[str]


def _short_run_refusal(
    version: int, linked: LinkedRun, gate: ActivationGate, facts: ShortRunFacts
) -> str | None:
    """Why a linked short run can't activate the candidate (LLD "6.1 Corpus version"; F05-T31): the scope
    rule, run again against the version active now with the short run's models config and judge, needs a
    full run, or the short run didn't ask a case it chooses, or its sweep compared another version than the
    active one."""
    scope = choose_scope(
        facts.candidate_documents,
        facts.candidate_tag,
        facts.baseline,
        gate.eval_set,
        gate.base_set,
        gate.fingerprints,
        model_config_version=linked.model_config_version,
        judge_model=linked.judge_model,
        max_documents=gate.max_documents,
    )
    if scope.kind == "full":
        return (
            f"the linked short run {linked.id} can't activate corpus version {version}: a full run is needed"
            f" ({'; '.join(scope.reasons)})"
        )
    missing = missing_cases(scope, facts.asked)
    if missing:
        return f"the linked short run {linked.id} didn't ask {', '.join(missing)}"
    assert facts.baseline is not None  # a short scope has a baseline
    if linked.swept_version != facts.baseline.version:
        return (
            f"the linked short run {linked.id} swept version {linked.swept_version}, and version"
            f" {facts.baseline.version} is active"
        )
    return None


def activation_refusal(
    version: int,
    linked: LinkedRun | None,
    active: LinkedRun | None,
    gate: ActivationGate,
    short: ShortRunFacts | None = None,
) -> str | None:
    """Why a candidate can't go live in production (LLD "6.1 Corpus version"), or None. Its linked run must be
    a passing run of that version, made in production with the models config that will be live and the eval
    set the repository holds (a changed dataset or eval judge prompt needs a new run), and the version's most
    recent stored run (a newer failing run overrides an older pass). The eval judge and the models config
    never change together: a judge change alone needs the run's `judge_agreement` at `JUDGE_AGREEMENT_MIN` or
    above. `active` is the active version's linked run; with none (the first gated
    activation), any judge is accepted. A linked short run (F05-T31) must also pass `_short_run_refusal` over
    `short`, what the database holds now."""
    if linked is None:
        return f"corpus version {version} has no linked eval run"
    if linked.corpus_version != version:
        return f"the linked eval run {linked.id} is of corpus version {linked.corpus_version}, not {version}"
    if not linked.passed:
        return f"the linked eval run {linked.id} did not pass"
    if linked.newer_run is not None:
        return f"a newer eval run of corpus version {version} ({linked.newer_run}) overrides run {linked.id}"
    if linked.app_env != "production":
        return f"the linked eval run {linked.id} was made with APP_ENV={linked.app_env}"
    if linked.model_config_version != gate.live_config_version:
        return f"the linked eval run {linked.id} measured another models config than the live models config"
    if linked.eval_set_version != gate.eval_set_version:
        return (
            f"the linked eval run {linked.id} measured eval set {linked.eval_set_version} and the repository "
            f"holds {gate.eval_set_version}"
        )
    judge = _judge_refusal(linked, active, gate.judge_agreement_min)
    if judge is not None or linked.run_kind != SHORT:
        return judge
    if short is None:
        raise ValueError("a linked short run is checked against what the database holds now")
    return _short_run_refusal(version, linked, gate, short)


def _judge_refusal(linked: LinkedRun, active: LinkedRun | None, judge_agreement_min: float) -> str | None:
    """The eval judge and the models config never change together, and a judge change alone needs its
    agreement (LLD "6.1 Corpus version")."""
    if active is None or linked.judge_model == active.judge_model:
        return None
    if linked.model_config_version != active.model_config_version:
        return (
            f"the eval judge and the models config both changed since the active version "
            f"({active.judge_model} to {linked.judge_model}); they never ship in the same version"
        )
    agreement = linked.judge_agreement
    if agreement is None or agreement < judge_agreement_min:
        return (
            f"the eval judge changed ({active.judge_model} to {linked.judge_model}) without an agreement of "
            f"{judge_agreement_min} or more (run {linked.id} has {agreement})"
        )
    return None


async def activate(version: int, *, store: CorpusStore, gate: ActivationGate | None) -> None:
    """With a `gate` (production), a version is activated only past `activation_refusal`; without one
    (`APP_ENV=local`), with no eval run (LLD "6.1 Corpus version")."""
    if gate is not None:
        linked, active = await store.linked_run(version), await store.active_linked_run()
        short = None
        if linked is not None and linked.run_kind == SHORT:  # read only for a short run (F05-T31)
            short = ShortRunFacts(
                await store.document_hashes(version),
                await store.embed_model_tag(version) or "",
                await read_baseline(store),
                await store.run_cases(linked.id),
            )
        refusal = activation_refusal(version, linked, active, gate, short)
        if refusal is not None:
            raise ActivationRefusedError(refusal)
    try:
        await store.activate(version)
    except LookupError as exc:
        raise ActivationRefusedError(str(exc)) from exc
