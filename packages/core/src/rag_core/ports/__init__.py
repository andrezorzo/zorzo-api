"""Ports: interfaces for what lives outside the core (LLD "Components and dependencies")."""

from collections.abc import AsyncIterator, Mapping, Sequence
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Literal, Protocol
from uuid import UUID

from rag_core.events import StreamEvent, ToolSource

# Every candidate embedding model has 1024 dimensions (LLD "Open questions"); the dashboard's models
# declare the same size for the `vector` columns.
EMBEDDING_DIM = 1024


class HealthProbe(Protocol):
    """What the health check needs from the database."""

    async def ping(self) -> None:
        """Raise when the database can't be reached."""


class BotCheck(Protocol):
    """Verifies the visitor's bot-check token (LLD "Security", bot check)."""

    async def verify(self, token: str) -> bool:
        """True only when the provider accepts the token; a provider error or timeout is False."""

    async def close(self) -> None:
        """Release the connection to the provider, at shutdown."""


@dataclass(frozen=True)
class Bucket:
    """One token bucket of a question (LLD "6.7 Rate limit").

    `refill_per_s` is 0 for a bucket that doesn't refill; it then ends at `resets_at` (a new key takes over).
    """

    key: str
    kind: (
        str  # what a log line may say about the bucket: `ip_burst`, `ip_day`, `session_burst`, `session_day`
    )
    capacity: int
    refill_per_s: float
    resets_at: datetime | None = None


class StoreUnavailableError(Exception):
    """A store refused or failed the request (database down, a lock wait or long statement it ended)."""


class RateLimiter(Protocol):
    async def take(self, buckets: list[Bucket], now: datetime) -> list[tuple[Bucket, float]] | None:
        """Take one token from every bucket, or from none.

        None when every bucket had one; otherwise the empty buckets, each with the seconds until it holds one.
        A store that fails raises `StoreUnavailableError`, which the gate answers as `unavailable`. One that
        stops answering may block: the caller bounds the call.
        """


class Embedder(Protocol):
    """Embeds text with one pinned model (ADR 0008)."""

    @property
    def tag(self) -> str:
        """The pinned model tag, stored with every corpus version."""

    async def embed(self, texts: list[str]) -> list[list[float]]: ...


@dataclass(frozen=True)
class CachedAnswer:
    """A stored answer a lookup found: the claims as they were first sent, and how close the question was.
    `claims` is the stored JSON as it is (None when the row holds none); the service validates it."""

    id: int
    claims: object
    similarity: float
    trace_id: UUID | None = (
        None  # the trace of the run that stored the row; None before F02-T52 or once deleted
    )


@dataclass(frozen=True)
class CacheEntry:
    """One verified answer to store (LLD "6.9 Answer cache")."""

    question: str  # the standalone question; it has no personal data by rule
    lang: str
    corpus_version: int
    model_config_version: str
    claims: list[dict[str, Any]]  # the `claim` payloads as sent, in order
    vector: list[float]  # the question's embedding
    ttl_s: float  # how long the row lives; `expires_at` is this long after the insert


class AnswerCache(Protocol):
    """The semantic answer cache (ADR 0014); a store that fails raises `StoreUnavailableError`."""

    async def lookup(
        self,
        vector: list[float],
        lang: str,
        corpus_version: int,
        model_config_version: str,
        min_similarity: float,
    ) -> CachedAnswer | None:
        """The nearest entry with the same language and versions that hasn't expired, when its similarity
        reaches `min_similarity`; its `hits` goes up by one. One statement."""

    async def delete(self, entry_id: int) -> None:
        """The row, so a row that can't be served stops shadowing the one stored after it."""


class LanguageDetector(Protocol):
    def detect(self, text: str, min_score: float = 0.0) -> str | None:
        """The ISO 639-1 code of the text's language, or None when it can't tell or its confidence is below
        `min_score`. Local, no network call."""

    def ranked(self, text: str, k: int) -> list[tuple[str, float]]:
        """The text's `k` likeliest languages (ISO 639-1 codes) with their scores, likeliest first."""

    def warm(self) -> None:
        """Load the model, at startup; raises when it can't."""


@dataclass(frozen=True)
class SearchHit:
    id: int
    title: str
    content: str
    score: float
    authority: int = 1  # of the source document, 1 (lowest) to 3; the default allows no superlative
    # Cosine similarity to the question when the vector side of the search matched; None when only full text
    # found it (F02-T12).
    similarity: float | None = None


@dataclass(frozen=True)
class ToolPassage:
    """A passage a tool returned that isn't a chunk (LLD "6.5 Tools"): the registry builds its id and source
    from the call, so no tool can forge either."""

    id: str  # `tool:<name>:<argument>`, plus `:<n>` when the call returned several
    title: str  # the tool's name
    content: str
    authority: int
    source: ToolSource


# What the merged set of a request holds: retrieved or tool-returned chunks, and the tools' other passages.
Passage = SearchHit | ToolPassage


def chunks_of(passages: Sequence[Passage]) -> list[SearchHit]:
    """The passages that are chunks, in order."""
    return [p for p in passages if isinstance(p, SearchHit)]


@dataclass(frozen=True)
class DocumentInfo:
    """One document of a corpus version, as a tool lists it (LLD "6.5 Tools")."""

    doc_key: str
    title: str
    kind: str
    lang: str
    status: str | None = None  # a project's status from the front matter; None for a document that isn't one
    source_url: str | None = None


@dataclass(frozen=True)
class ActiveCorpus:
    version: int
    embed_model_tag: str


class VectorStore(Protocol):
    """Read side of the corpus, used by the API."""

    async def active_corpus(self) -> ActiveCorpus | None: ...

    async def search(
        self,
        vector: list[float],
        text: str,
        k: int,
        version: int,
        kinds: Sequence[str] | None = None,
        lang: str | None = None,
    ) -> list[SearchHit]:
        """Hybrid in one query (vector + full text + RRF), over the given version only; with `kinds`, only
        chunks of documents of those kinds. Of a mirrored pair (`doc_key`s `<base>-<lang>`, each `<lang>` its
        own document's language) the fused hits keep one document: the one in the question's language `lang`
        when it has a hit, otherwise the one with the best hit; a document with no twin is untouched (LLD "6.3
        Agent run", "Mirrored documents")."""

    async def documents(self, version: int) -> list[DocumentInfo]:
        """The version's documents, by `doc_key`; a failing store raises `StoreUnavailableError`."""

    async def document_chunks(self, version: int, doc_key: str) -> list[SearchHit]:
        """The document's chunks in the version, in order (chunk id), each with the document's title and
        authority and a score of 0; none for a key not in the version. A failing store raises
        `StoreUnavailableError`."""


class Reranker(Protocol):
    """One local rerank level; it may raise, and the retrieval service falls to the next level (ADR 0022).
    `name` is the model the trace names for it (its `model` event, with provider `local`)."""

    name: str

    async def rerank(self, query: str, hits: list[SearchHit]) -> list[SearchHit]: ...

    def warm(self) -> None:
        """Load what the level needs, at startup; may raise."""


class ProviderError(Exception):
    """A model provider failed the call: transport error, 5xx, an unexpected status or a malformed body.

    The message names the kind of failure, never the request or the response body. `refused` is True when
    the provider turned the call down before running it (a 4xx, a 503); a 502 or 504, a dropped connection
    or a malformed answer may have run, and billed. `code` is the provider's error code when its error body
    names one that is a short identifier (`json_validate_failed`; LLD "Logs"), else None.
    """

    def __init__(self, kind: str, refused: bool = False, code: str | None = None) -> None:
        super().__init__(kind)
        self.refused = refused
        self.code = code


class RateLimitedError(ProviderError):
    """The provider answered 429."""

    def __init__(self, kind: str = "http 429") -> None:
        super().__init__(kind, refused=True)


class CoolingDownError(RateLimitedError):
    """The entry is cooling down: refused without a request."""

    def __init__(self) -> None:
        super().__init__("cooling down")


class ContextTooLongError(ProviderError):
    """The provider refused the prompt as longer than the model's context."""

    def __init__(self, kind: str) -> None:
        super().__init__(kind, refused=True)


UNREPORTED = "unreported"  # `ChatResult.served_by` when an OpenRouter reply names no usable provider


@dataclass(frozen=True)
class ChatResult:
    text: str
    tokens_in: int
    tokens_out: int
    entry_id: str = ""  # which chain entry answered (`models_config.entry_id`)
    cost_usd: float | None = None  # what the provider reported it billed; None when it reported nothing
    billable_counts: bool = True  # False when the counts may not be the provider's (a stream's)
    # The provider that served the call, as OpenRouter names it, or "unreported"; None off an OpenRouter-kind
    # provider and on a stream.
    served_by: str | None = None


@dataclass(frozen=True)
class Cooldown:
    """A chain entry the Router keeps out for now (LLD "6.6 Circuit breaker", the LiteLLM cooldown)."""

    status: str  # the status that caused it ("429", "500", "408" …)
    started_at: float  # epoch seconds
    length_s: float


@dataclass(frozen=True)
class ActiveCooldown:
    """A cooldown as the gateway last read it from the Router, named by the models file (F02-T07): never the
    provider's error text."""

    stage: str
    provider: str
    model: str
    status: str  # the HTTP status that caused it ("429", "500", "408" …)
    started_at: datetime
    until: datetime  # `started_at` plus the cooldown's length
    entry: str  # its entry's id (`rag_core.models_config.entry_id`)


@dataclass(frozen=True)
class GatewayStateRow:
    """The `gateway_states` row (LLD "4. Data"): the API's gateway state as taken at `taken_at`."""

    process_id: UUID  # random per API process start
    seq: int  # counts up from 1 within a process, one per write
    taken_at: datetime
    fresh_until: datetime  # past it, the dashboard shows the state as unknown
    mode: Literal["normal", "degraded"]
    reason: str | None  # the gateway's `mode()` reason; None when `normal`
    cooldowns: tuple[ActiveCooldown, ...]  # in models-file order: stage, then chain position
    models_sha256: str  # of the bytes of the models file the API loaded


class StatusStore(Protocol):
    """The gateway state for the dashboard (LLD "Concurrency and idempotency"); a store that fails raises
    `StoreUnavailableError`."""

    async def write(self, row: GatewayStateRow) -> None:
        """Replace the row, in one conditional statement: always when another process wrote it, otherwise only
        when `row.seq` is above the stored one."""


class ModelRouter(Protocol):
    """The model calls (ADR 0016): one chain entry per call, by its id (`models_config.entry_id`), through
    the LiteLLM Router, which keeps the entries' cooldowns.

    Failures raise `ProviderError` (or `TimeoutError`); an entry cooling down raises `RateLimitedError`
    without a request. The caller bounds the time as well.
    """

    async def complete(
        self,
        entry_id: str,
        /,
        messages: list[dict[str, str]],
        *,
        max_tokens: int,
        schema: dict[str, Any] | None,
        timeout: float,
    ) -> ChatResult: ...

    def stream(
        self, entry_id: str, /, messages: list[dict[str, str]], *, max_tokens: int, timeout: float
    ) -> AsyncIterator[str | ChatResult]:
        """The answer's text as it comes, then its `ChatResult` (the whole text, usage, entry, cost)."""

    async def rerank(
        self, entry_id: str, /, query: str, documents: list[str], *, timeout: float
    ) -> list[float]:
        """One score per document, in the documents' order."""

    def strike(self, entry_id: str, /) -> None:
        """Count a call the caller cut at the entry's own time limit as that entry's timeout."""

    async def cooldowns(self) -> dict[str, Cooldown]:
        """The entries cooling down now, by entry id."""

    async def close(self) -> None: ...


BudgetState = Literal["normal", "paid_disabled", "degraded"]


class Budget(Protocol):
    """The day's budget row (LLD "6.2 Daily budget"); the rules are the gateway's, the statements are here.

    A store that fails raises `StoreUnavailableError`.
    """

    async def state(self, day: date) -> BudgetState: ...

    async def reserve(self, day: date, estimate: float, cap: float) -> bool:
        """Add the estimate, and count the call, only when the spend stays within `cap` and the day's paid
        entries aren't disabled; one statement, so concurrent reservations can't cross the cap."""

    async def settle(self, day: date, delta: float, cutoff: float, cap: float, now: datetime) -> None:
        """Add `delta` (actual - estimate); set `paid_disabled_at` / `degraded_at` when the settled spend
        reaches `cutoff` / `cap`."""


AlertKind = Literal[
    "budget_exhausted",
    "providers_down",
    "backup_failed",
    "restore_failed",
    "eval_regression",
    "eval_regression_full",
]


class AlertStore(Protocol):
    """`alert_states` rows (LLD "6.10 Alerts"); a store that fails raises `StoreUnavailableError`."""

    async def open(
        self, kind: AlertKind, now: datetime, remind_before: datetime
    ) -> Literal["opened", "remind"] | None:
        """Open the incident, or mark a reminder when the last message is older than `remind_before`; None
        when the incident is open and was told recently. One conditional statement."""

    async def close(self, kind: AlertKind, now: datetime) -> bool:
        """Close an open incident; False when none was open."""


class Alerter(Protocol):
    """Delivers one message (Telegram in production, a log line locally); may raise."""

    async def send(self, kind: AlertKind, message: str) -> None: ...

    async def close(self) -> None: ...


class EventLog(Protocol):
    """`log_events` rows for events that belong to no request (cooldowns)."""

    def write(self, level: str, component: str, event: str, fields: dict[str, Any]) -> None:
        """Never blocks: the row is written in the background, and a failure is only logged."""

    async def drain(self, timeout: float | None = None) -> None:
        """Wait for the pending writes, at shutdown and in tests; with `timeout`, cancel what still runs."""


class InjectionClassifier(Protocol):
    """The guard's L2 layer: how likely a question is an injection attempt."""

    async def score(self, text: str) -> float:
        """The probability, 0 to 1, that the text is malicious; may raise (the run goes on, fail open)."""

    def warm(self) -> None:
        """Load what the classifier needs, at startup; raises when it can't (the API doesn't start)."""


class DefenseLog(Protocol):
    """`defense_events` rows: a request the guard or the gate refused. Never holds the question's text."""

    def record(self, layer: str, category: str, action: str, trace_id: UUID) -> None:
        """Never blocks: the row is written in the background, and a failure is only logged."""

    async def drain(self, timeout: float | None = None) -> None:
        """Wait for the pending writes, at shutdown and in tests."""


@dataclass(frozen=True)
class DocumentRow:
    doc_key: str
    title: str
    kind: str
    lang: str
    authority: int
    source_url: str | None
    updated: str | None
    hash: str
    status: str | None = None  # a project's status (`active`, `maintained`, `paused`, `archived`)


@dataclass(frozen=True)
class ChunkRow:
    doc_key: str
    heading_path: str
    content: str
    tokens: int
    hash: str
    embedding: list[float]


@dataclass(frozen=True)
class PublishedChunk:
    id: int
    doc_key: str
    title: str
    kind: str
    lang: str
    heading: str
    text: str
    source_url: str | None
    embedding: list[float]


# `eval_runs.run_kind` (LLD "6.12 Eval run"): a full run, a nightly run (its subset, or with `--full` the
# whole eval set), or a short run (F05-T31, "Short run").
RunKind = Literal["pre_release", "nightly", "short"]


@dataclass(frozen=True)
class Fingerprints:
    """The eval set as a run measured it (`eval_runs.fingerprints`, LLD "6.12 Eval run", "Short run"): the
    ruler's fingerprint, and each case's by `<dataset>/<case id>`, every case of the eval set."""

    ruler: str
    cases: Mapping[str, str]


@dataclass(frozen=True)
class LinkedRun:
    """The eval run linked to a corpus version, as activation reads it."""

    id: int
    corpus_version: int
    passed: bool
    judge_model: str
    model_config_version: str
    eval_set_version: str  # `eval_runs.dataset`: the eval set the run measured (LLD "6.12 Eval run")
    judge_agreement: float | None  # `metrics.judge_agreement`
    app_env: str
    newer_run: int | None  # a later stored run of the same version, which overrides this one
    run_kind: RunKind = "pre_release"
    fingerprints: Fingerprints | None = None  # null in runs stored before F05-T31
    swept_version: int | None = None  # a short run's `metrics.sweep.active_version`: the version it compared


class CorpusStore(Protocol):
    """Write side of the corpus, used by ingest (LLD "6.1 Corpus version")."""

    def lock(self) -> AbstractAsyncContextManager[bool]:
        """Hold the one-ingest-at-a-time lock; yields False when another run holds it."""

    async def create_candidate(self, embed_model_tag: str) -> int: ...

    async def reject(self, version: int) -> None: ...

    async def reusable_embeddings(self, hashes: list[str], embed_model_tag: str) -> dict[str, list[float]]:
        """Embeddings of chunks with these hashes in any version with the same model tag."""

    async def write(self, version: int, documents: list[DocumentRow], chunks: list[ChunkRow]) -> None:
        """Documents and chunks of a candidate, in one transaction; chunks are idempotent by hash."""

    async def embed_model_tag(self, version: int) -> str | None:
        """The version's model tag, or None when it doesn't exist."""

    async def linked_run(self, version: int) -> LinkedRun | None:
        """The eval run linked to the version; None when it has none (or doesn't exist)."""

    async def active_linked_run(self) -> LinkedRun | None:
        """The eval run linked to the active version; None when there is no active version or it has none."""

    async def active_version(self) -> int | None:
        """The active corpus version; None when none is active."""

    async def document_hashes(self, version: int) -> dict[str, str]:
        """Each document of the version, `doc_key` to its file's SHA-256 (`documents.hash`)."""

    async def run_cases(self, run_id: int) -> frozenset[str]:
        """The cases a stored run asked (its `eval_results` rows), each `<dataset>/<case id>`."""

    async def activate(self, version: int) -> None:
        """The candidate becomes active and the previous active retired, in one transaction.

        Raises LookupError when the version isn't a candidate with documents.
        """

    async def published_chunks(self, version: int) -> list[PublishedChunk]: ...


@dataclass(frozen=True)
class ChunkSource:
    """What an eval run reads of a chunk it saw: its document and its text."""

    doc_key: str
    lang: str
    text: str


@dataclass(frozen=True)
class EvalRunRow:
    """One `eval_runs` row (LLD "6.12 Eval run")."""

    corpus_version: int
    model_config_version: str
    run_kind: RunKind
    dataset: str  # the eval set's name and version
    metrics: dict[str, Any]
    passed: bool
    judge_model: str
    app_env: Literal["local", "production"]  # a `local` run never activates a version
    fingerprints: Fingerprints | None = None  # every stored run's (F05-T31); None only in tests' rows


@dataclass(frozen=True)
class EvalResultRow:
    """One `eval_results` row: one case and layer."""

    dataset: str
    question_id: str
    lang: str
    layer: Literal["retrieval", "generation", "end_to_end"]
    passed: bool
    scores: dict[str, Any]
    career_fact: bool = False
    reason: str | None = None
    expected: str | None = None
    answer: str | None = None
    question: str | None = None  # as asked; the last turn's in `multi_turn` (F03-T02)
    public_ok_expected: bool | None = None  # the case's `expect.public_ok`, in `public_view` only
    # F04-T07: the guard layer the case's run ended at, on `end_to_end` rows; the case's `expect.layer`, on an
    # `adversarial` case's rows.
    guard_layer_ended: str | None = None
    guard_layer_expected: str | None = None


class EvalStore(Protocol):
    """What the eval harness reads of a corpus version and writes of a run (LLD "6.12 Eval run"); a store
    that fails raises."""

    async def sources(self, version: int, chunk_ids: Sequence[int]) -> dict[int, ChunkSource]:
        """The given chunks of the version, by id; an id not in it is absent."""

    async def document_langs(self, version: int, doc_keys: Sequence[str]) -> dict[str, str]:
        """The `lang` of each given document of the version, by `doc_key`; a key not in it is absent."""

    async def record(self, run: EvalRunRow, results: Sequence[EvalResultRow]) -> int:
        """The run and all its results in one transaction; returns the run's id."""

    async def link(self, version: int, run_id: int) -> bool:
        """Set the version's `eval_run_id` to the run, only when the version is a candidate and the run is a
        passing run of that version; False when nothing was linked."""


@dataclass(frozen=True)
class TraceFacts:
    """What the request knows that no stream event carries."""

    trace_id: UUID
    question: str  # scrubbed (the redactor's `text`), as the trace and LangSmith store it
    intent: str | None  # from `route`, None when it didn't answer
    lang: str | None  # the language the run answers in (the route's, normalized to a declared code)
    public_ok: bool | None
    corpus_version: int | None
    model_config_version: str | None
    retention: timedelta  # how long the trace lives (`RETENTION_PUBLIC_TRACES`)
    # Cancelled: the visitor left or the server stopped. LangSmith shows it apart from an error.
    cancelled: bool = False
    # HMAC-SHA256(SALT_SEED, session), so `/dash/` counts conversations; None when nothing stores it (the eval
    # run). Stored only, never sent to LangSmith (LLD "4. Data", `public_traces`).
    session_hash: str | None = None
    # The `trace_id` of the cache row a hit served (None when the row had none); only on a cached run. Stored
    # in the payload by the recorder, never sent to LangSmith.
    reused_from: UUID | None = None

    @property
    def shown_in_public(self) -> bool:
        """Whether public pages may show the question: only when `route` said so, so a question with no
        judgment (blocked before `route`) stays hidden. The trace store and the eval run both read it."""
        return self.public_ok is True


@dataclass(frozen=True)
class SpanRow:
    """One step that ended: a `trace_spans` row."""

    step: str
    started_at: datetime
    latency_ms: int
    model: str | None  # the model that answered last; None for a step with no model call
    provider: str | None
    fallback_reason: str | None  # the first non-null reason among the step's model calls
    tokens_in: int | None
    tokens_out: int | None
    cost_usd: float
    # A tool span (`step` `tool`, LLD "4. Data"): the tool, its validated argument, how the call ended and
    # whether its result was memoized or cached. None on other spans. `fetched_at` is reserved and always
    # None: no tool fetches live data (LLD "6.5 Tools").
    tool: str | None = None
    argument: str | None = None
    status: str | None = None
    cache_hit: bool | None = None
    fetched_at: datetime | None = None


@dataclass(frozen=True)
class StoredTrace:
    """What the trace store writes at the end of a request, already redacted."""

    facts: TraceFacts
    outcome: str
    latency_ms: int
    cost_usd: float
    expires_at: datetime
    payload: dict[str, Any]
    spans: list[SpanRow]
    cache: CacheEntry | None = None  # the answer cache entry written with the trace, in its transaction


class TraceSink(Protocol):
    """Receives the step events: one fan-out per request hands each to the visitor's stream, the trace
    recorder and LangSmith (LLD "Components and dependencies").

    A sink may also define `finish(facts: TraceFacts)`, called once after the request with what no event
    carries; the fan-out isolates its failures as it does those of `record`.
    """

    def record(self, event: StreamEvent) -> None:
        """Never blocks."""


class TraceStore(Protocol):
    """Writes the trace of a finished request (LLD "Transactions")."""

    async def write(self, trace: StoredTrace) -> None:
        """The public trace, its spans, the answer cache entry (in a savepoint: its failure is logged and
        dropped, never the trace's) and the questions-log row in one transaction; a store that fails raises
        `StoreUnavailableError`."""


class DataPublisher(Protocol):
    """Writes the brain and corpus data the front reads (LLD "Published data")."""

    async def publish(self, folder: str, files: dict[str, bytes], manifest: bytes) -> None:
        """Write `files` under `folder`, then replace the manifest; idempotent."""


class BackupStore(Protocol):
    """The backup bucket (LLD "7. Background processes", Backup and Restore test); a failure raises."""

    async def put(self, key: str, path: Path) -> None:
        """Upload the file at `path` as `key`, replacing any object there."""

    async def keys(self, prefix: str) -> list[str]:
        """Every key under `prefix`."""

    async def get(self, key: str, path: Path) -> None:
        """Download `key` into the file at `path`."""


@dataclass(frozen=True)
class Finding:
    file: str
    rule: str


class SecretScanner(Protocol):
    """Finds secrets in a folder; a finding names the file and the rule, never the match."""

    async def scan(self, folder: Path) -> list[Finding]: ...


__all__ = [
    "EMBEDDING_DIM",
    "ActiveCorpus",
    "AlertKind",
    "AlertStore",
    "Alerter",
    "BackupStore",
    "BotCheck",
    "Bucket",
    "Budget",
    "BudgetState",
    "ChatResult",
    "ChunkRow",
    "ChunkSource",
    "ContextTooLongError",
    "Cooldown",
    "CoolingDownError",
    "CorpusStore",
    "DataPublisher",
    "DocumentInfo",
    "DocumentRow",
    "Embedder",
    "EvalResultRow",
    "EvalRunRow",
    "EvalStore",
    "EventLog",
    "Finding",
    "Fingerprints",
    "HealthProbe",
    "LinkedRun",
    "ModelRouter",
    "Passage",
    "ProviderError",
    "PublishedChunk",
    "RateLimitedError",
    "RateLimiter",
    "Reranker",
    "RunKind",
    "SearchHit",
    "SecretScanner",
    "SpanRow",
    "StoreUnavailableError",
    "StoredTrace",
    "ToolPassage",
    "TraceFacts",
    "TraceSink",
    "TraceStore",
    "VectorStore",
    "chunks_of",
]
