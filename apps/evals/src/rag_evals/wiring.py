"""What the eval command and the probe share (LLD "6.12 Eval run"): the config read from files, the checks
before any model call, and a run's graph, gateways and services, wired as the API wires them."""

import argparse
import asyncio
import math
import sys
import time
from collections.abc import AsyncIterator, Callable, Collection, Coroutine, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from typing import Any, NoReturn
from uuid import UUID

import anyio
import structlog
import yaml
from pydantic import ValidationError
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
)
from rag_core.adapters.language import FastTextLanguageDetector
from rag_core.adapters.pgvector_store import PgCorpusStore, PgVectorStore, check_text_search
from rag_core.adapters.postgres import Database
from rag_core.adapters.run_budget import SPENT_DECIMALS, RunBudget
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
from rag_core.evals.datasets import EvalSet, NightlySubset, load_eval_set
from rag_core.evals.faults import FaultSwitch, FaultyRouter, FaultyTool
from rag_core.evals.judge import EvalJudge
from rag_core.evals.leaks import LeakCheck
from rag_core.evals.nightly import load_nightly
from rag_core.evals.runner import PRE_RELEASE, EvalWiring, Layer
from rag_core.evals.scope import fingerprints
from rag_core.evals.stage import CandidateStage, candidate_entry, candidate_models, parse_candidate
from rag_core.limits import Limits, load_limits
from rag_core.models_config import Entry, ModelsConfig, config_version, load_models, pinned_entry
from rag_core.ports import (
    Embedder,
    Fingerprints,
    InjectionClassifier,
    LanguageDetector,
    Reranker,
    RunKind,
    TraceSink,
)
from rag_core.services.answer_cache import DisabledAnswerCache
from rag_core.services.gateway import ModelGateway
from rag_core.services.guard import CanaryWatch, new_canary, with_canary
from rag_core.services.question_words import QuestionWords
from rag_core.services.redact import Redactor
from rag_core.services.suggestion import Suggestions
from rag_core.telemetry import configure_logging

from rag_evals.settings import EvalSettings

log = structlog.get_logger()


@dataclass(frozen=True)
class RunConfig:
    """Everything read from files, before the run touches the database or a model."""

    domain: DomainConfig
    intents: dict[str, Intent]
    prompts: Prompts  # as loaded, without the canary
    eval_set: EvalSet
    evals: EvalConfig
    limits: Limits
    models: ModelsConfig  # the run's: with a stage candidate, its stage holds the candidate alone
    judge_models: ModelsConfig
    judge_limits: Limits  # `limits` with the eval judge's own timeout (F02-T45), for its gateway only
    model_config_version: str  # of `models`
    nightly: NightlySubset | None = None  # a nightly run's subset: with `--nightly` only, not with `--full`
    weekly: bool = False  # the weekly full run, `--nightly --full` (F05-T31): the whole eval set
    base_set: NightlySubset | None = None  # a sized pre-release run's base set, the nightly subset (F05-T31)
    fingerprints: Fingerprints | None = None  # the eval set's, as every stored run records it (F05-T31)

    @property
    def run_kind(self) -> RunKind:
        return "nightly" if self.nightly is not None or self.weekly else PRE_RELEASE

    def budget(self) -> tuple[float, str]:
        """The paid spend cap the run reserves against, and its name: a nightly run's over its subset, or
        `EVAL_RUN_BUDGET_USD` (the weekly full run's too)."""
        return self.evals.budget(self.run_kind, whole_set=self.weekly)


class VersionRefusedError(Exception):
    """The corpus version can't be evaluated: missing, or embedded by another model than the one loaded."""


# Finds a stage candidate's entry in the models config, by provider and model: `candidate_entry` (free only)
# or the probe's `probe_entry` (free or paid). Raises `ConfigError`.
EntryLookup = Callable[[ModelsConfig, str, str], Entry]


def read_config(
    settings: EvalSettings,
    models_file: Path | None,
    candidate: tuple[CandidateStage, str] | None = None,
    *,
    lookup: EntryLookup = candidate_entry,
    nightly: bool = False,
    weekly: bool = False,
    sized: bool = False,
) -> RunConfig:
    """The run's config; `candidate` (a stage and `<provider>/<model>`) pins that stage to the entry `lookup`
    finds, alone (`candidate_models`); `nightly` reads the domain's nightly subset too, unless `weekly` (the
    weekly full run asks the whole eval set); `sized` (a pre-release run sized to the change) reads it as its
    base set. Raises `ConfigError` (a candidate the config doesn't hold included), ValueError, `DomainError`,
    `OSError` or a YAML error."""
    domain = load_domain(settings.domain)
    intents = load_intents(settings.domain, domain.document_kinds)
    check_domain(domain, intents)
    prompts = load_prompts(settings.domain, intents)
    limits = load_limits(settings.limits_file)
    models = load_models(models_file or settings.models_path)
    if candidate is not None:
        stage, text = candidate
        models = candidate_models(models, stage, lookup(models, *parse_candidate(text)))
    evals = load_eval_config(settings.evals_file)
    eval_set = load_eval_set(settings.domain, domain.languages)
    subset = (
        load_nightly(settings.domain, eval_set, domain.languages)
        if (nightly and not weekly) or sized
        else None
    )
    return RunConfig(
        domain=domain,
        intents=intents,
        prompts=prompts,
        eval_set=eval_set,
        evals=evals,
        limits=limits,
        models=models,
        judge_models=evals.judge.models(models),
        judge_limits=evals.judge.limits(limits),
        model_config_version=config_version(models, limits, prompts, intents),
        nightly=subset if nightly else None,
        weekly=nightly and weekly,
        base_set=subset if sized else None,
        fingerprints=fingerprints(eval_set, evals),
    )


def check_provider(
    models: ModelsConfig,
    name: str,
    keys: Mapping[str, str | None],
    app_env: str,
    role: str = "the eval judge",
) -> None:
    """The provider `name` of `role` (the eval judge, a stage candidate), before any model call: in production
    it can't be NVIDIA's (ADR 0017), and its key is required in any environment (it may be in no chain of the
    models file, and a run whose every call to it fails would spend for nothing)."""
    provider = models.providers[name]
    refuse_nvidia_in_production(name, provider, app_env)
    if provider.key_env is not None and keys[name] is None:
        raise ConfigError(f"{provider.key_env} is required for {role} (provider {name})")


def check_judge_budget(config: RunConfig) -> None:
    """A paid eval judge needs a budget above 0 for the run's kind (`EVAL_RUN_BUDGET_USD`, or a nightly
    run's `NIGHTLY_RUN_BUDGET_USD`): with 0, its first judged call would stop the run, after the agent had
    already spent the free quota (owner's decision, 2026-12-07, LLD "6.12 Eval run", "Spend"). Raises
    `ConfigError` naming the budget."""
    cap, name = config.budget()
    if config.evals.judge.paid and cap <= 0:
        raise ConfigError(f"the eval judge is paid and {name} is 0")


@dataclass(frozen=True)
class Started:
    """What a command checked before the database, the embedder or any model."""

    settings: EvalSettings
    config: RunConfig
    keys: dict[str, str | None]


def start(
    prog: str,
    models_file: Path | None,
    candidate: tuple[CandidateStage, str] | None,
    *,
    check: Callable[[RunConfig], object] | None = None,
    judge: bool = True,
    lookup: EntryLookup = candidate_entry,
    nightly: bool = False,
    weekly: bool = False,
    sized: bool = False,
) -> Started:
    """A command's start-up: the settings, with `nightly` both Telegram values in production (a regression
    must not go unheard: LLD "6.12 Eval run", "Nightly run"), and the config (`lookup`, `nightly`, `weekly`
    and `sized`: `read_config`'s), with `judge` the eval judge's budget (`check_judge_budget`), the command's
    own `check`
    of it, then the keys, the eval judge's provider (with `judge`) and the pinned entry's. Exits 1 naming the
    refusal (`prog`: refusing to start, or to run)."""
    try:
        settings = EvalSettings()  # type: ignore[call-arg]
        configure_logging(settings.app_env, settings.log_level)
        if nightly:
            settings.require_telegram_in_production("the nightly run's eval_regression alert")
        config = read_config(
            settings, models_file, candidate, lookup=lookup, nightly=nightly, weekly=weekly, sized=sized
        )  # before any write or model call
        if judge:
            check_judge_budget(config)
        if check is not None:
            check(config)
    except (ValidationError, DomainError, ValueError, ConfigError, yaml.YAMLError, OSError) as exc:
        refuse(prog, "start", exc)
    try:
        keys = provider_keys(config.models, settings.provider_keys(), settings.app_env)
        if judge:
            check_provider(config.models, config.evals.judge.provider, keys, settings.app_env)
        if candidate is not None:
            stage = candidate[0]
            pinned = pinned_entry(config.models, stage)  # the stage holds the entry alone
            check_provider(
                config.models, pinned.provider, keys, settings.app_env, f"the {stage} stage's entry"
            )
    except ConfigError as exc:
        refuse(prog, "run", exc)
    return Started(settings, config, keys)


def positive(text: str) -> int:
    """An option's whole number, at least 1 (an argparse type)."""
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a whole number: {text!r}") from None
    if value < 1:
        raise argparse.ArgumentTypeError(f"at least 1: {text!r}")
    return value


def pause_seconds(text: str) -> float:
    """A pause in seconds: a number, at least 0 (an argparse type)."""
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a number of seconds: {text!r}") from None
    if not math.isfinite(value) or value < 0:
        raise argparse.ArgumentTypeError(f"a pause is at least 0 seconds: {text!r}")
    return value


def finish(prog: str, main: Coroutine[Any, Any, int]) -> NoReturn:
    """Runs a command's main and exits with its code; a `ConfigError` it raises (e.g. `EMBEDDER=fake` outside
    `APP_ENV=local`) is a refusal to run."""
    try:
        sys.exit(asyncio.run(main))
    except ConfigError as exc:
        refuse(prog, "run", exc)


def refuse(prog: str, what: str, reason: Exception | str) -> NoReturn:
    """Prints why the command refuses to `what` (start, run), an exception or a message, and exits 1."""
    print(f"{prog}: refusing to {what}: {reason}", file=sys.stderr)
    sys.exit(1)


async def version_problem(db: Database, config: RunConfig, version: int, embed_tag: str) -> str | None:
    """Why the version can't be evaluated: missing, or embedded by another model than the one loaded."""
    tag = await PgCorpusStore(db, config.domain.languages).embed_model_tag(version)
    if tag is None:
        return f"corpus version {version} does not exist"
    if tag != embed_tag:
        return f"corpus version {version} was embedded by {tag}, not by the loaded {embed_tag}"
    return None


async def active_version(db: Database, config: RunConfig) -> int | None:
    """The active corpus version, read once at the start of a nightly run."""
    limits = config.limits
    vectors = PgVectorStore(db, limits.rrf_k, limits.search_min_similarity, config.domain.languages)
    corpus = await vectors.active_corpus()
    return None if corpus is None else corpus.version


@dataclass(frozen=True)
class Run:
    """An open run: its corpus version, its gateways (the agent's, which records every call, and the eval
    judge's), its wiring, its store, its database (a nightly run's alerts) and its budget (its paid spend)."""

    version: int
    gateway: ModelGateway
    judge_gateway: ModelGateway
    wiring: EvalWiring
    store: PgEvalStore
    db: Database
    budget: RunBudget


def run_budget(config: RunConfig) -> RunBudget:
    """The run's budget in memory: `EVAL_RUN_BUDGET_USD`, or a nightly run's `NIGHTLY_RUN_BUDGET_USD`."""
    return RunBudget(*config.budget())


def spent_usd(budget: RunBudget) -> float:
    """The run's settled paid spend, in US$, as the summary prints it."""
    return round(budget.spent, SPENT_DECIMALS)


def build_judge_gateway(config: RunConfig, keys: Mapping[str, str | None], budget: RunBudget) -> ModelGateway:
    """The eval judge's gateway: its one pinned entry, cut at the judge's own timeout, reserving against the
    run's `budget`; no database."""
    return build_run_gateway(config.judge_models, keys, config.judge_limits, budget)


@asynccontextmanager
async def open_run(
    settings: EvalSettings,
    config: RunConfig,
    keys: Mapping[str, str | None],
    version: int | None,
    layers: Collection[Layer],
    *,
    paid_first: bool,
) -> AsyncIterator[Run]:
    """The run on corpus version `version` (None: the active one, a nightly run's), closed on exit;
    `paid_first`: the agent's gateway calls each stage's paid entry first (the eval judge's has one entry).
    Raises `VersionRefusedError` before any model call when the version can't be evaluated or none is
    active."""
    db = Database(settings.database_url)
    gateways: list[ModelGateway] = []
    try:
        await check_text_search(db, config.domain.languages.values())
        embedder = build_embedder(settings)
        if version is None:
            version = await active_version(db, config)
            if version is None:
                raise VersionRefusedError("no active corpus version to run the nightly subset on")
        problem = await version_problem(db, config, version, embedder.tag)
        if problem is not None:
            raise VersionRefusedError(problem)
        budget = run_budget(config)
        # The faults a `faults` case injects, in this process (F04-T06): around the agent's router only, never
        # the eval judge's, and around each tool of the registry. Disarmed, they pass everything through, so a
        # run with no `faults` case (a stage-candidate run, the probe) measures the plain router and tools.
        faults = FaultSwitch()
        gateway = build_run_gateway(
            config.models,
            keys,
            config.limits,
            budget,
            wrap_router=partial(FaultyRouter, switch=faults),
            paid_first=paid_first,
        )
        gateways.append(gateway)  # closed on exit even when the judge gateway's build raises
        judge_gateway = build_judge_gateway(config, keys, budget)
        gateways.append(judge_gateway)
        wiring = await build_wiring(
            settings, config, db, version, embedder, (gateway, judge_gateway), budget, layers, faults
        )
        yield Run(version, gateway, judge_gateway, wiring, PgEvalStore(db), db, budget)
    finally:
        for gw in gateways:
            await gw.close()
        await db.close()


def stage_wiring(config: RunConfig, run: Run) -> EvalWiring:
    """The run's wiring for a stage-candidate run (F03-T08): the judged optional metrics dropped, since its
    results file keeps `STAGE_METRICS` and their calls would spend for nothing. The eval judge holds none of
    their prompts, so its usage never lists them."""
    judged = config.eval_set.metrics.judged()
    prompts = {name: text for name, text in config.eval_set.judge_prompts.items() if name not in judged}
    return replace(
        run.wiring,
        judge=EvalJudge(run.judge_gateway, prompts, config.limits),
        picks=config.eval_set.metrics.without_judged(),
    )


async def build_wiring(
    settings: EvalSettings,
    config: RunConfig,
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
    await warm_models(layers, classifier, detector, local)
    vectors = PgVectorStore(db, limits.rrf_k, limits.search_min_similarity, domain.languages)
    cache = DisabledAnswerCache()  # nothing looked up or stored: a cached answer would measure nothing
    suggestions = Suggestions(load_examples(settings.domain, domain.languages), embedder)
    redactor = Redactor(domain.pii_allowlist, [*settings.secret_values(), canary])
    defenses = LogDefenseLog()
    # The run's version is what the tools offer and read (LLD "6.5 Tools").
    tools = build_registry(
        settings.domain,
        config.intents,
        tool_ports(domain, vectors, embedder, local, limits),
        wrap_tool=partial(FaultyTool, switch=faults),
    )

    services = AgentServices(
        gateway=gateway,
        embedder=embedder,
        store=vectors,
        rerankers=local,
        limits=limits,
        prompts=prompts,
        intents=config.intents,
        languages=tuple(domain.languages),
        language_names=domain.language_names,
        classifier=classifier,
        defenses=defenses,
        suggestions=suggestions,
        cache=cache,
        canary=watch,
        redactor=redactor,
        detector=detector,
        tools=tools,
        contact=domain.contact,
        link_hosts=domain.link_hosts,
        question_words=QuestionWords(domain.languages, domain.own_terms),
    )

    def context(sink: TraceSink, trace_id: UUID, deadline_at: float) -> AgentContext:
        return services.context(sink, version, deadline_at, trace_id, now=time.time())

    return EvalWiring(
        agent=build_graph(memory.in_memory()),
        context=context,
        embedder=embedder,
        vectors=vectors,
        rerankers=local,
        gateway=gateway,  # the retrieval layer's remote rerank level, paid from the run's budget
        limits=limits,
        store=PgEvalStore(db),
        judge=EvalJudge(judge_gateway, config.eval_set.judge_prompts, limits),
        detector=detector,
        leaks=LeakCheck(watch, prompts),
        redactor=redactor,
        budget_reached=lambda: budget.reached,
        targets=config.evals.targets,
        foreign_language_min=config.evals.foreign_language_min,
        languages=tuple(domain.languages),
        judge_agreement=config.evals.judge.agreement,
        tools=tools,
        calls=gateway,
        picks=config.eval_set.metrics,
        retry_wait_s=config.evals.retry_wait_s,
        unmeasured_max=config.evals.unmeasured_max,
        faults=faults,
    )


async def warm_models(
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
