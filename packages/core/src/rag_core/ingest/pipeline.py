"""Ingest run and activation (LLD "6.1 Corpus version")."""

from dataclasses import dataclass
from pathlib import Path

import structlog

from rag_core.domain import DomainConfig, Example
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
    vectors = await embedder.embed([f"{d.heading_path}\n{d.content}" for d in missing]) if missing else []
    fresh = {d.hash: v for d, v in zip(missing, vectors, strict=True)}
    chunk_rows = [
        ChunkRow(key, d.heading_path, d.content, d.tokens, d.hash, reusable.get(d.hash) or fresh[d.hash])
        for key, d in drafts
    ]
    await store.write(version, doc_rows, chunk_rows)
    return Summary(
        version, "candidate", len(doc_rows), len(chunk_rows), len(missing), len(drafts) - len(missing)
    )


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


def activation_refusal(
    version: int, linked: LinkedRun | None, active: LinkedRun | None, judge_agreement_min: float
) -> str | None:
    """Why a candidate can't go live in production (LLD "6.1 Corpus version"), or None: its linked run must be
    a passing run of that version, and the eval judge and the models config never change together. A judge
    change alone needs the run's `judge_agreement` at `JUDGE_AGREEMENT_MIN` or above. `active` is the active
    version's linked run; with none (the first gated activation), any judge is accepted."""
    if linked is None:
        return f"corpus version {version} has no linked eval run"
    if linked.corpus_version != version:
        return f"the linked eval run {linked.id} is of corpus version {linked.corpus_version}, not {version}"
    if not linked.passed:
        return f"the linked eval run {linked.id} did not pass"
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


async def activate(
    version: int, *, store: CorpusStore, require_eval: bool, judge_agreement_min: float | None = None
) -> None:
    """With `require_eval` (production), a version is activated only past `activation_refusal`, which needs
    `judge_agreement_min`."""
    if require_eval:
        if judge_agreement_min is None:
            raise ValueError("a gated activation needs JUDGE_AGREEMENT_MIN")
        linked, active = await store.linked_run(version), await store.active_linked_run()
        refusal = activation_refusal(version, linked, active, judge_agreement_min)
        if refusal is not None:
            raise ActivationRefusedError(refusal)
    try:
        await store.activate(version)
    except LookupError as exc:
        raise ActivationRefusedError(str(exc)) from exc
