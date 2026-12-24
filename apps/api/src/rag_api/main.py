"""FastAPI app factory: validates settings, loads the domain and reflects the schema at startup.

The tool registry is built in one place, `rag_api.wiring.wire_tools`, from the app's own parts."""

import asyncio
import time
from collections.abc import AsyncIterator, Mapping
from contextlib import AsyncExitStack, asynccontextmanager

import anyio
import langsmith
import structlog
from fastapi import FastAPI
from rag_core.adapters.alerts import build_alerter
from rag_core.adapters.answer_cache import PgAnswerCache
from rag_core.adapters.defense_log import PostgresDefenseLog
from rag_core.adapters.factory import (
    build_classifier,
    build_embedder,
    build_gateway,
    build_rerankers,
    build_tracer,
    provider_keys,
)
from rag_core.adapters.langsmith_tracer import CLOSE_MIN_S
from rag_core.adapters.language import FastTextLanguageDetector
from rag_core.adapters.pgvector_store import PgVectorStore, check_text_search
from rag_core.adapters.postgres import (
    SHORT_STATEMENT_S,
    Database,
    checkpoint_setup_connection,
    open_checkpoint_pool,
)
from rag_core.adapters.rate_limit import PostgresRateLimiter
from rag_core.adapters.status_store import PostgresStatusStore
from rag_core.adapters.trace_store import PostgresTraceStore
from rag_core.adapters.turnstile import TurnstileBotCheck
from rag_core.agent import memory
from rag_core.agent.graph import build_graph
from rag_core.background import BackgroundTasks
from rag_core.domain import (
    Intent,
    Prompts,
    check_domain,
    load_domain,
    load_examples,
    load_intents,
    load_prompts,
)
from rag_core.limits import Limits, load_limits
from rag_core.models_config import config_version, load_models_file
from rag_core.services.answer_cache import AnswerCacheService
from rag_core.services.gate import Gate
from rag_core.services.gateway import SHUTDOWN_DRAIN_S, ModelGateway
from rag_core.services.guard import CanaryWatch, with_canary
from rag_core.services.question_words import QuestionWords
from rag_core.services.redact import Redactor
from rag_core.services.status import StatusReporter
from rag_core.services.suggestion import Suggestions
from rag_core.telemetry import configure_logging

from rag_api import ask, errors, health, wiring
from rag_api.body_limit import BodyLimit
from rag_api.settings import ApiSettings

# The checkpoint pool's wait for its own workers at shutdown, against psycopg_pool's 5 s default: it closes
# before the `SHUTDOWN_DRAIN_S` drains, and the whole must stay within Docker's 10 s.
CHECKPOINT_POOL_CLOSE_S = 1.0
# The checkpointer's schema and migrations at startup: a database that hangs them (a lock held elsewhere)
# stops the API after this, loudly, instead of leaving it starting for good. Migrations may outlast a request
# statement, so the bound is the whole step, not each statement.
CHECKPOINT_SETUP_S = 60.0
# The gateway state's in-flight write at shutdown (F02-T07): it is one short statement, so it gets that long,
# then is cancelled, before the closes after it start their own `SHUTDOWN_DRAIN_S`, within Docker's 10 s.
STATUS_STOP_S = SHORT_STATEMENT_S
# Reading the active corpus version and its tools' argument values at startup, best effort: the first
# request reads them again when this fails. The bound covers the corpus read too, so a stalled database (a
# lock held on `corpus_versions`) doesn't hold startup.
TOOLS_WARM_UP_S = 5.0
# Embedding the example questions at startup, best effort: the first abstention embeds them again when this
# fails. A cold start measured 2.7 s at worst on the dev machine; 15 s is about 5x that for the slower VPS,
# and under the Ollama client's 120 s, so this bound, not the client, ends a hung call (async embedders only).
SUGGESTIONS_WARM_UP_S = 15.0

log = structlog.get_logger()


async def _warm_rerankers(app: FastAPI) -> None:
    """Load rerank models at startup, so the first visitor after a deploy doesn't wait for it."""
    for level in app.state.rerankers:
        try:
            await anyio.to_thread.run_sync(level.warm)
        except Exception:
            # Not fatal: the rerank falls to the next level at question time (ADR 0022).
            log.warning("rerank_warmup_failed", level=type(level).__name__, exc_info=True)


async def _set_up_checkpoints(url: str) -> None:
    """The checkpointer's schema and migrations, within `CHECKPOINT_SETUP_S`; past it, the timeout stops the
    API like any other setup failure."""
    try:
        async with asyncio.timeout(CHECKPOINT_SETUP_S), checkpoint_setup_connection(url) as conn:
            await memory.setup(conn)
    except TimeoutError:
        log.error("checkpoint_setup_timed_out", timeout_s=CHECKPOINT_SETUP_S)
        raise


async def _close_traces(app: FastAPI) -> None:
    """The trace writes first (they end LangSmith's last runs), then LangSmith's queue, within one
    `SHUTDOWN_DRAIN_S` in all (and `CANCEL_WAIT_S` for what a stuck write cancels). The tracer always gets
    `CLOSE_MIN_S` (its in-flight wait plus the queue's floor; `close` enforces it), so a stuck write can't
    leave it none. The writes get what is left, which `SHUTDOWN_DRAIN_S > CLOSE_MIN_S` keeps above zero
    (`test_the_trace_writes_get_part_of_the_shutdown_drain` pins it); at zero they would be cancelled at once,
    even one about to commit."""
    loop = asyncio.get_running_loop()
    ends_at = loop.time() + SHUTDOWN_DRAIN_S
    await app.state.trace_writes.drain(max(0.0, SHUTDOWN_DRAIN_S - CLOSE_MIN_S))
    await anyio.to_thread.run_sync(app.state.tracer.close, ends_at - loop.time())


async def _shut_down(app: FastAPI) -> None:
    """The independent closes, at once: the bot check's client, the gateway's background work (budget
    settles, alerts), the pending defense rows and the traces (which carry the answer cache's entries).
    Each failure is logged, never stops the rest; the whole takes about `SHUTDOWN_DRAIN_S`, within Docker's
    10 s."""
    closing = {
        "bot_check": app.state.gate.bot_check.close(),
        "gateway": app.state.gateway.close(),
        "defenses": app.state.defenses.drain(SHUTDOWN_DRAIN_S),
        "traces": _close_traces(app),
    }
    results = await asyncio.gather(*closing.values(), return_exceptions=True)
    for name, result in zip(closing, results, strict=True):
        if isinstance(result, BaseException):
            log.error("shutdown_failed", part=name, error=type(result).__name__)


async def _warm_language_detector(app: FastAPI) -> None:
    """Load the language detector's model at startup. Not fatal: the degraded-mode cache lookup reads a
    failing detector as a miss."""
    try:
        await anyio.to_thread.run_sync(app.state.language_detector.warm)
    except Exception as exc:
        log.warning("language_detector_warmup_failed", error=type(exc).__name__)


async def _warm_suggestions(app: FastAPI) -> None:
    """Embed the example questions at startup, within `SUGGESTIONS_WARM_UP_S`; not fatal, `closest` embeds
    them on first use. The bound's `TimeoutError` is logged like any failure; a cancel from outside (the
    classifier failing) propagates."""
    try:
        async with asyncio.timeout(SUGGESTIONS_WARM_UP_S):
            await app.state.suggestions.warm()
    except Exception as exc:
        log.warning("suggestions_warmup_failed", error=type(exc).__name__)


async def _warm_tools(app: FastAPI) -> None:
    """Read the active corpus version and its tools' argument values, all within `TOOLS_WARM_UP_S`; not fatal,
    a request reads them. The bound's `TimeoutError` is logged like any failure; a cancel from outside (the
    classifier failing) propagates."""
    deadline_at = asyncio.get_running_loop().time() + TOOLS_WARM_UP_S
    try:
        async with asyncio.timeout_at(deadline_at):
            corpus = await app.state.vector_store.active_corpus()
            if corpus is not None:
                await app.state.tools.warm(corpus.version, deadline_at)
    except Exception as exc:
        log.warning("tools_warmup_failed", error=type(exc).__name__)


async def _warm_up(app: FastAPI) -> None:
    """Together: the models load in threads, the examples embed over the network. Unlike the rerank levels,
    the classifier has no next level: a guard silently off is worse than a failed deploy, so a file that is
    missing or doesn't match its hash stops the API. Its failure cancels the other warm-ups before the
    database closes, and is raised as itself, even if another warm-up ever raises too."""
    try:
        async with asyncio.TaskGroup() as warm_ups:
            warm_ups.create_task(_warm_rerankers(app))
            classifier = warm_ups.create_task(anyio.to_thread.run_sync(app.state.classifier.warm))
            warm_ups.create_task(_warm_suggestions(app))
            warm_ups.create_task(_warm_language_detector(app))
            warm_ups.create_task(_warm_tools(app))
    except ExceptionGroup as group:
        error = None if classifier.cancelled() else classifier.exception()
        raise (error or group.exceptions[0]) from None


def _gateway(
    settings: ApiSettings, limits: Limits, db: Database, prompts: Prompts, intents: Mapping[str, Intent]
) -> tuple[ModelGateway, str, str]:
    """The model gateway, the `model_config_version` of what it loaded (LLD "Configuration") and the SHA-256
    of the models file's bytes (the gateway state's `models_sha256`); `prompts` are the domain's, without the
    canary."""
    models, models_sha256 = load_models_file(settings.models_path)
    keys = provider_keys(models, settings.provider_keys(), settings.app_env)
    return (
        build_gateway(models, keys, db, build_alerter(settings), limits),
        config_version(models, limits, prompts, intents),
        models_sha256,
    )


def create_app(settings: ApiSettings) -> FastAPI:
    configure_logging(settings.app_env, settings.log_level)
    # The domain package (domain_<name>, ADR 0011) holds what makes the generic core about one
    # person: languages, contact, prompts. DOMAIN selects it.
    domain = load_domain(settings.domain)
    limits = load_limits(settings.limits_file)
    db = Database(settings.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with AsyncExitStack() as shutdown:  # unwinds last in, first out
            shutdown.push_async_callback(db.close)  # the database closes last, after everything that writes
            shutdown.push_async_callback(_shut_down, app)
            await db.reflect()
            await check_text_search(
                db, domain.languages.values()
            )  # a language Postgres can't search stops it
            # The conversation store: its schema and the library's migrations, then the graph over it. A
            # failure stops the API like a missing table. The saver needs the running loop.
            await _set_up_checkpoints(settings.database_url)
            pool = await open_checkpoint_pool(settings.database_url)
            # First: the runs that use it ended with the server.
            shutdown.push_async_callback(pool.close, CHECKPOINT_POOL_CLOSE_S)
            app.state.agent = build_graph(memory.checkpointer(pool))
            await _warm_up(app)
            # The gateway state for the dashboard, from the gateway the app serves with (the tests replace
            # it before start). Stopped first at shutdown, before the gateway it reads closes.
            app.state.status = StatusReporter(
                app.state.gateway, PostgresStatusStore(db), app.state.models_sha256
            )
            app.state.status.start()
            shutdown.push_async_callback(app.state.status.stop, STATUS_STOP_S)
            yield

    app = FastAPI(title="rag-api", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.domain = domain
    app.state.intents = load_intents(settings.domain, domain.document_kinds)
    check_domain(domain, app.state.intents)
    # The canary goes into the prompts once they are loaded and hashed (cross-task decision X5).
    canary = settings.canary.get_secret_value()
    loaded_prompts = load_prompts(settings.domain, app.state.intents)
    app.state.prompts = with_canary(loaded_prompts, canary)
    app.state.canary_watch = CanaryWatch(canary)
    app.state.question_words = QuestionWords(domain.languages, domain.own_terms)  # stemmers built once
    app.state.clock = time.time  # wall clock for the conversation's idle limit; the tests move it
    app.state.db = db
    app.state.limits = limits
    app.state.embedder = build_embedder(settings)
    app.state.classifier = build_classifier(settings)
    app.state.defenses = PostgresDefenseLog(db)
    # A bad examples.yaml stops the API too.
    app.state.suggestions = Suggestions(load_examples(settings.domain, domain.languages), app.state.embedder)
    app.state.gateway, app.state.model_config_version, app.state.models_sha256 = _gateway(
        settings, limits, db, loaded_prompts, app.state.intents
    )
    # The local rerank levels; the graph's `retrieve` puts the gateway's paid reranker ahead of them, and
    # search-only and the tools use them alone (LLD "6.3 Agent run", "Rerank").
    app.state.rerankers = build_rerankers(settings)
    app.state.vector_store = PgVectorStore(db, limits.rrf_k, limits.search_min_similarity, domain.languages)
    # The domain's tools, read through the store and the retrieval pipeline; an intent naming a tool it lacks
    # stops the API.
    app.state.tools = wiring.wire_tools(
        settings.domain,
        domain,
        app.state.intents,
        app.state.vector_store,
        app.state.embedder,
        app.state.rerankers,
        limits,
    )
    # The session hash's key (LLD "4. Data", `public_traces`): the salt seed itself, as the daily IP salt's.
    app.state.session_key = settings.salt_seed.get_secret_value().encode()
    app.state.gate = Gate(
        TurnstileBotCheck(settings.turnstile_secret.get_secret_value(), limits.timeout_turnstile),
        PostgresRateLimiter(db),
        app.state.gateway.event_log,
        limits,
        app.state.session_key,
        settings.app_env,
        app.state.defenses,
    )
    app.state.language_detector = FastTextLanguageDetector()
    # Everything the stored trace gets passes this first (LLD "Security", trace redaction); the answer cache's
    # skip reads personal data the same way (LLD "6.9 Answer cache").
    app.state.redactor = Redactor(domain.pii_allowlist, settings.secret_values())
    app.state.answer_cache = AnswerCacheService(
        PgAnswerCache(db),
        app.state.embedder,
        limits,
        app.state.model_config_version,
        domain.languages,
        app.state.redactor,
    )
    app.state.trace_sinks = []  # extra sinks next to the stream and the recorder, for the tests
    # LangChain's own tracing would send the graph's state unredacted: off, key or not (LLD "Tracing").
    langsmith.configure(enabled=False)
    key = settings.langsmith_api_key
    app.state.tracer = build_tracer(
        key.get_secret_value() if key else None, settings.langsmith_project, settings.langsmith_endpoint
    )
    app.state.trace_store = PostgresTraceStore(db)
    app.state.trace_writes = BackgroundTasks()  # the end-of-request writes, drained at shutdown
    # Added before the error middleware, so it runs inside it and its refusal carries the trace id.
    app.add_middleware(BodyLimit, limit=lambda: app.state.limits.max_body_bytes)
    errors.install(app)
    app.include_router(health.router)
    app.include_router(ask.router)
    return app
