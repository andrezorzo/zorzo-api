"""The eval command (LLD "6.12 Eval run").

    python -m rag_evals --version N [--dataset NAME ...] [--layer LAYER] [--models FILE] [--pause SECONDS]
    python -m rag_evals --nightly [--pause SECONDS]

Runs the domain's eval set on corpus version N (a candidate too), prints the report and one JSON summary line,
stores a full run and links it to its candidate when it passes. Exits 0 on a passing run (or a partial run
that finished) and 1 on a failing run or any failure. `--nightly` runs the domain's nightly subset on the
active version with the API's models file, stores it as a `nightly` run, links nothing and opens or closes the
`eval_regression` alert (F03-T05). The contract is in apps/evals/AGENTS.md ("Commands").
"""

import argparse
import asyncio
import json
import math
import sys
import time
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

import anyio
import structlog
import yaml
from pydantic import ValidationError
from rag_core.adapters.alerts import LogAlerter, PostgresAlertStore, TelegramAlerter
from rag_core.adapters.defense_log import LogDefenseLog
from rag_core.adapters.eval_store import PgEvalStore
from rag_core.adapters.factory import (
    ConfigError,
    build_classifier,
    build_embedder,
    build_rerankers,
    build_run_gateway,
    provider_keys,
    refuse_nvidia_in_production,
    rerank_chain,
)
from rag_core.adapters.language import FastTextLanguageDetector
from rag_core.adapters.pgvector_store import PgCorpusStore, PgVectorStore, check_text_search
from rag_core.adapters.postgres import Database
from rag_core.adapters.run_budget import RunBudget
from rag_core.agent import memory
from rag_core.agent.context import AgentContext, AgentServices
from rag_core.agent.graph import build_graph
from rag_core.domain import (
    DomainConfig,
    DomainError,
    Intent,
    Prompts,
    build_registry,
    check_domain,
    load_domain,
    load_examples,
    load_intents,
    load_prompts,
    tool_ports,
)
from rag_core.evals.config import EvalConfig, load_eval_config
from rag_core.evals.datasets import DATASETS, EvalSet, NightlySubset, load_eval_set, load_nightly
from rag_core.evals.faults import FaultSwitch
from rag_core.evals.judge import EvalJudge
from rag_core.evals.leaks import LeakCheck
from rag_core.evals.runner import (
    LAYERS,
    EvalWiring,
    Layer,
    MissingSourcesError,
    ToolExpectationError,
    nightly_alert,
    report_lines,
    run_eval,
    save,
)
from rag_core.limits import Limits, load_limits
from rag_core.models_config import ModelsConfig, config_version, load_models
from rag_core.ports import Alerter, Embedder, InjectionClassifier, LanguageDetector, Reranker, TraceSink
from rag_core.services.alerts import Alerts
from rag_core.services.answer_cache import DisabledAnswerCache
from rag_core.services.gateway import ModelGateway
from rag_core.services.guard import CanaryWatch, new_canary, with_canary
from rag_core.services.redact import Redactor
from rag_core.services.suggestion import Suggestions
from rag_core.telemetry import configure_logging

from rag_evals.settings import EvalSettings

log = structlog.get_logger()

NIGHTLY = "--nightly"
# What a nightly run decides itself (the active version, the API's models file, every dataset and layer), so
# none of them is accepted with it.
NOT_WITH_NIGHTLY = ("version", "models", "dataset", "layer")


@dataclass(frozen=True)
class _Config:
    """Everything read from files, before the run touches the database or a model."""

    domain: DomainConfig
    intents: dict[str, Intent]
    prompts: Prompts  # as loaded, without the canary
    eval_set: EvalSet
    evals: EvalConfig
    limits: Limits
    models: ModelsConfig
    judge_models: ModelsConfig
    model_config_version: str
    nightly: NightlySubset | None  # with `--nightly` only


def _read_config(settings: EvalSettings, models_file: Path | None, nightly: bool = False) -> _Config:
    domain = load_domain(settings.domain)
    intents = load_intents(settings.domain, domain.document_kinds)
    check_domain(domain, intents)
    prompts = load_prompts(settings.domain, intents)
    limits = load_limits(settings.limits_file)
    models = load_models(models_file or settings.models_path)
    evals = load_eval_config(settings.evals_file)
    eval_set = load_eval_set(settings.domain, domain.languages)
    return _Config(
        domain=domain,
        intents=intents,
        prompts=prompts,
        eval_set=eval_set,
        evals=evals,
        limits=limits,
        models=models,
        judge_models=evals.judge.models(models),
        model_config_version=config_version(models, limits, prompts, intents),
        nightly=load_nightly(settings.domain, eval_set, domain.languages) if nightly else None,
    )


async def _version_problem(db: Database, config: _Config, version: int, embed_tag: str) -> str | None:
    """Why the version can't be evaluated: missing, or embedded by another model than the one loaded."""
    tag = await PgCorpusStore(db, config.domain.languages).embed_model_tag(version)
    if tag is None:
        return f"corpus version {version} does not exist"
    if tag != embed_tag:
        return f"corpus version {version} was embedded by {tag}, not by the loaded {embed_tag}"
    return None


async def _active_version(db: Database, config: _Config) -> int | None:
    """The active corpus version, read once at the start of a nightly run."""
    limits = config.limits
    vectors = PgVectorStore(db, limits.rrf_k, limits.search_min_similarity, config.domain.languages)
    corpus = await vectors.active_corpus()
    return None if corpus is None else corpus.version


def _alerts(settings: EvalSettings, db: Database, limits: Limits) -> tuple[Alerts, Alerter]:
    """The nightly run's alerts over `alert_states` (LLD "6.10 Alerts"): Telegram in production (both values
    were checked at startup), a log line locally. Returns the alerter too, for closing."""
    alerter: Alerter = LogAlerter()
    if settings.app_env == "production" and settings.telegram_bot_token and settings.telegram_chat_id:
        alerter = TelegramAlerter(
            settings.telegram_bot_token.get_secret_value(), settings.telegram_chat_id.get_secret_value()
        )
    return Alerts(PostgresAlertStore(db), alerter, limits), alerter


async def _main(
    args: argparse.Namespace, settings: EvalSettings, config: _Config, keys: Mapping[str, str | None]
) -> int:
    db = Database(settings.database_url)
    gateways: list[ModelGateway] = []
    try:
        await check_text_search(db, config.domain.languages.values())
        embedder = build_embedder(settings)
        version = args.version
        if config.nightly is not None:
            version = await _active_version(db, config)
            if version is None:
                log.error("eval_refused", reason="no active corpus version to run the nightly subset on")
                return 1
        problem = await _version_problem(db, config, version, embedder.tag)
        if problem is not None:
            log.error("eval_refused", reason=problem)
            return 1
        cap = config.evals.run_budget_usd if config.nightly is None else config.evals.nightly_run_budget_usd
        budget = RunBudget(cap)
        # The faults a `faults` case injects, in this process (F04-T06): around the agent's router only, never
        # the eval judge's, and around each tool of the registry.
        faults = FaultSwitch()
        gateway = build_run_gateway(config.models, keys, config.limits, budget, wrap_router=faults.router)
        judge_gateway = build_run_gateway(
            config.judge_models, keys, config.limits, budget, config.evals.judge.json_object_entries()
        )
        gateways += [gateway, judge_gateway]
        layers: list[Layer] = [args.layer] if args.layer else list(LAYERS)
        wiring = await _wiring(
            settings, config, db, version, embedder, (gateway, judge_gateway), budget, layers, faults
        )
        report = await run_eval(
            config.eval_set,
            version,
            wiring,
            datasets=args.dataset,
            layers=layers,
            pause_s=args.pause,
            subset=config.nightly,
        )
        store = PgEvalStore(db)
        run_id, linked = await save(
            report,
            store,
            model_config_version=config.model_config_version,
            judge_model=config.evals.judge.name,
            app_env=settings.app_env,
        )
        if config.nightly is not None:
            alerts, alerter = _alerts(settings, db, config.limits)
            try:
                await nightly_alert(report, run_id, alerts)  # never raises: a failure is logged
            finally:
                await alerter.close()
        for line in report_lines(report):
            print(line, file=sys.stderr)
        summary = {**report.summary(), "stored": run_id is not None, "run_id": run_id, "linked": linked}
        print(json.dumps({"summary": summary}), flush=True)
        finished = report.stopped is None and (report.passed or (report.partial and report.passed is None))
        return 0 if finished else 1
    except (MissingSourcesError, ToolExpectationError, DomainError) as exc:
        log.error("eval_refused", reason=str(exc))
        return 1
    except ConfigError:
        raise  # reported by main()
    except Exception as exc:
        # The type only: a LiteLLM or OpenAI error's text relays the provider's message, which can quote the
        # request (the prompt, a key fragment); a traceback would print it.
        log.error("eval_failed", error=type(exc).__name__)
        return 1
    finally:
        for gw in gateways:
            await gw.close()
        await db.close()


def _check_judge_provider(
    models: ModelsConfig, name: str, keys: Mapping[str, str | None], app_env: str
) -> None:
    """The eval judge's provider `name`, before any model call: in production it can't be NVIDIA's (ADR 0017),
    and its key is required in any environment (it may be in no chain of the models file, and a run whose
    every judge call fails would spend for nothing)."""
    provider = models.providers[name]
    refuse_nvidia_in_production(name, provider, app_env)
    if provider.key_env is not None and keys[name] is None:
        raise ConfigError(f"{provider.key_env} is required for the eval judge (provider {name})")


async def _wiring(
    settings: EvalSettings,
    config: _Config,
    db: Database,
    version: int,
    embedder: Embedder,
    gateways: tuple[ModelGateway, ModelGateway],
    budget: RunBudget,
    layers: Collection[Layer],
    faults: FaultSwitch,
) -> EvalWiring:
    """The graph and its services as the API wires them, less the gate, the answer cache and the stored
    trace, plus the eval judge (the second gateway) and the fault switch around each tool."""
    gateway, judge_gateway = gateways
    domain, limits = config.domain, config.limits
    canary = new_canary()  # a fresh one per run: the leak check needs no configured secret
    prompts = with_canary(config.prompts, canary)
    watch = CanaryWatch(canary)
    classifier = build_classifier(settings)
    local = build_rerankers(settings)
    detector = FastTextLanguageDetector()
    await _warm_models(layers, classifier, detector, local)
    vectors = PgVectorStore(db, limits.rrf_k, limits.search_min_similarity, domain.languages)
    rerankers = rerank_chain(gateway, local)
    cache = DisabledAnswerCache()  # nothing looked up or stored: a cached answer would measure nothing
    suggestions = Suggestions(load_examples(settings.domain, domain.languages), embedder)
    redactor = Redactor(domain.pii_allowlist, [*settings.secret_values(), canary])
    defenses = LogDefenseLog()
    # The run's version is what the tools offer and read (LLD "6.5 Tools").
    tools = build_registry(
        settings.domain,
        config.intents,
        tool_ports(domain, vectors, embedder, local, limits),
        wrap_tool=faults.tool,
    )

    services = AgentServices(
        gateway=gateway,
        embedder=embedder,
        store=vectors,
        rerankers=rerankers,
        limits=limits,
        prompts=prompts,
        intents=config.intents,
        languages=tuple(domain.languages),
        classifier=classifier,
        defenses=defenses,
        suggestions=suggestions,
        cache=cache,
        canary=watch,
        redactor=redactor,
        tools=tools,
        contact=domain.contact,
        link_hosts=domain.link_hosts,
    )

    def context(sink: TraceSink, trace_id: UUID, deadline_at: float) -> AgentContext:
        return services.context(sink, version, deadline_at, trace_id, now=time.time())

    return EvalWiring(
        agent=build_graph(memory.in_memory()),
        context=context,
        embedder=embedder,
        vectors=vectors,
        rerankers=rerankers,
        limits=limits,
        store=PgEvalStore(db),
        judge=EvalJudge(judge_gateway, config.eval_set.judge_prompts, limits),
        detector=detector,
        leaks=LeakCheck(watch, prompts),
        redactor=redactor,
        exhausted=lambda: budget.exhausted,
        targets=config.evals.targets,
        languages=tuple(domain.languages),
        judge_agreement=config.evals.judge.agreement,
        tools=tools,
        faults=faults,
    )


async def _warm_models(
    layers: Collection[Layer],
    classifier: InjectionClassifier,
    detector: LanguageDetector,
    local: Sequence[Reranker],
) -> None:
    """The models load together, as the API's startup does; the cases then run one at a time, so their
    latencies aren't skewed by each other. The retrieval layer runs no guard and detects no language, so a
    retrieval-only run loads neither model."""
    warm_ups = [_warm_reranker(level) for level in local]
    if set(layers) != {"retrieval"}:
        warm_ups += [anyio.to_thread.run_sync(classifier.warm), anyio.to_thread.run_sync(detector.warm)]
    await asyncio.gather(*warm_ups)


async def _warm_reranker(level: Reranker) -> None:
    try:
        await anyio.to_thread.run_sync(level.warm)
    except Exception:  # the rerank chain falls to the next level, as in the API
        log.warning("rerank_warmup_failed", level=type(level).__name__, exc_info=True)


def _seconds(text: str) -> float:
    """A pause in seconds: a number, at least 0."""
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a number of seconds: {text!r}") from None
    if not math.isfinite(value) or value < 0:
        raise argparse.ArgumentTypeError(f"a pause is at least 0 seconds: {text!r}")
    return value


def main() -> None:
    parser = argparse.ArgumentParser(prog="rag_evals", description=__doc__.splitlines()[0])
    parser.add_argument("--version", type=int, metavar="N", help="the corpus version to evaluate")
    parser.add_argument(
        NIGHTLY,
        action="store_true",
        help="the domain's nightly subset on the active version with the API's models file, stored as a"
        " nightly run",
    )
    parser.add_argument(
        "--dataset", action="append", choices=DATASETS, help="only this dataset (repeatable); not stored"
    )
    parser.add_argument("--layer", choices=LAYERS, help="only this layer; not stored")
    parser.add_argument("--models", type=Path, help="models config (default: the API's)")
    parser.add_argument(
        "--pause",
        type=_seconds,
        default=0.0,
        metavar="SECONDS",
        help="sleep between cases, never after the last (default: 0)",
    )
    args = parser.parse_args()
    if args.nightly:
        for name in NOT_WITH_NIGHTLY:
            if getattr(args, name) is not None:
                parser.error(f"argument --{name}: not allowed with argument {NIGHTLY}")
    elif args.version is None:
        parser.error(f"the following arguments are required: --version (or {NIGHTLY})")
    try:
        settings = EvalSettings()  # type: ignore[call-arg]
        configure_logging(settings.app_env, settings.log_level)
        if args.nightly and settings.app_env == "production" and not settings.telegram_ready:
            # A regression must not go unheard (LLD "6.12 Eval run", "Nightly run").
            raise ValueError(
                "TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are required by --nightly in production"
            )
        config = _read_config(settings, args.models, args.nightly)  # before any write or model call
    except (ValidationError, DomainError, ValueError, yaml.YAMLError, OSError) as exc:
        print(f"rag-evals: refusing to start: {exc}", file=sys.stderr)
        sys.exit(1)
    try:
        # The keys and the eval judge's provider are checked before the database, the embedder or a model.
        keys = provider_keys(config.models, settings.provider_keys(), settings.app_env)
        _check_judge_provider(config.models, config.evals.judge.provider, keys, settings.app_env)
        sys.exit(asyncio.run(_main(args, settings, config, keys)))
    except ConfigError as exc:  # e.g. EMBEDDER=fake outside APP_ENV=local, a missing provider key
        print(f"rag-evals: refusing to run: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
