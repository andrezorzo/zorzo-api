"""Builds the adapters chosen by settings; the apps call these at startup."""

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING

from rag_core.adapters.postgres import Database
from rag_core.limits import Limits
from rag_core.models_config import STAGES, ModelsConfig, Provider
from rag_core.ports import (
    Alerter,
    AlertStore,
    Budget,
    Embedder,
    EventLog,
    InjectionClassifier,
    ModelRouter,
    Reranker,
)
from rag_core.services.gateway import ModelGateway
from rag_core.settings import AppSettings

if TYPE_CHECKING:
    from rag_core.adapters.langsmith_tracer import LangSmithTracer


class ConfigError(RuntimeError):
    pass


def _require_local(settings: AppSettings, what: str) -> None:
    if settings.app_env != "local":
        raise ConfigError(f"{what} is accepted only with APP_ENV=local")


def build_embedder(settings: AppSettings) -> Embedder:
    if settings.embedder == "fake":
        _require_local(settings, "EMBEDDER=fake")
        from rag_core.adapters.fake_embedder import HashEmbedder

        return HashEmbedder()
    from rag_core.adapters.ollama import OllamaEmbedder

    return OllamaEmbedder(settings.ollama_url, settings.embed_model_tag)


def build_rerankers(settings: AppSettings) -> list[Reranker]:
    """The rerank chain: the local level (or the pass-through fake); the fused order is the last resort.

    Imports are lazy so ingest, which never reranks, doesn't load onnxruntime.
    """
    if settings.reranker == "fake":
        _require_local(settings, "RERANKER=fake")
        from rag_core.adapters.fake_reranker import FakeReranker

        return [FakeReranker()]
    from rag_core.adapters.local_reranker import LocalReranker

    return [LocalReranker(settings.rerank_cache_dir)]


def build_classifier(settings: AppSettings) -> InjectionClassifier:
    """The L2 injection classifier. Lazy imports: only the API loads onnxruntime for it."""
    if settings.guard_classifier == "fake":
        _require_local(settings, "GUARD_CLASSIFIER=fake")
        from rag_core.adapters.fake_guard import FakeClassifier

        return FakeClassifier()
    from rag_core.adapters.prompt_guard import PromptGuardClassifier

    return PromptGuardClassifier(settings.guard_cache_dir)


def provider_keys(
    models: ModelsConfig, keys: Mapping[str, str | None], app_env: str
) -> dict[str, str | None]:
    """Each provider's key; in production a provider a chain uses needs its key, and can't be NVIDIA's: its
    hosted trial is for tests and evals only (ADR 0017), whatever file MODELS_FILE names."""
    used = {e.provider for name in STAGES for e in models.stage(name).chain}
    found: dict[str, str | None] = {}
    for name, provider in models.providers.items():
        if name in used:
            refuse_nvidia_in_production(name, provider, app_env)
        key = None
        if provider.key_env is not None:
            if provider.key_env not in keys:
                raise ConfigError(f"provider {name}: unknown key variable {provider.key_env}")
            key = keys[provider.key_env]
            if key is None and app_env == "production" and name in used:
                raise ConfigError(f"{provider.key_env} is required in production (provider {name})")
        found[name] = key
    return found


def refuse_nvidia_in_production(name: str, provider: Provider, app_env: str) -> None:
    """NVIDIA's hosted endpoints can't serve production: the trial is for tests and evals only (ADR 0017)."""
    if app_env == "production" and provider.is_nvidia:
        raise ConfigError(f"provider {name}: NVIDIA's hosted endpoints can't serve production (ADR 0017)")


def build_gateway(
    models: ModelsConfig,
    keys: Mapping[str, str | None],
    db: Database,
    alerter: Alerter,
    limits: Limits,
) -> ModelGateway:
    """The model gateway: LiteLLM for the calls (ADR 0016), the Postgres stores for the budget, the alerts and
    the cooldown rows. `keys` maps each provider to its key (`provider_keys`)."""
    from rag_core.adapters.alerts import PostgresAlertStore
    from rag_core.adapters.budget import PostgresBudget
    from rag_core.adapters.event_log import PostgresEventLog

    return _gateway(
        models, keys, limits, PostgresBudget(db), PostgresAlertStore(db), alerter, PostgresEventLog(db)
    )


def build_run_gateway(
    models: ModelsConfig,
    keys: Mapping[str, str | None],
    limits: Limits,
    budget: Budget,
    wrap_router: Callable[[ModelRouter], ModelRouter] | None = None,
    paid_first: bool = False,
) -> ModelGateway:
    """An eval run's gateway (LLD "6.12 Eval run", spend): paid calls reserve against the run's `budget`,
    cooldowns and alerts go to the log only, never to `log_events`, `alert_states` or Telegram. It records
    every call for its per-call stats (`ModelGateway.stats`): a run is bounded, so its records are.
    `wrap_router`, when given, wraps the router the gateway calls (the faults the eval injects, F04-T06).
    `paid_first` walks each stage's paid entry first, then the free ones (`EVAL_PAID_FIRST`, F02-T15)."""
    from rag_core.adapters.alerts import LogAlerter, LogAlertStore
    from rag_core.adapters.event_log import LogEventLog

    return _gateway(
        models,
        keys,
        limits,
        budget,
        LogAlertStore(),
        LogAlerter(),
        LogEventLog(),
        record_calls=True,
        wrap_router=wrap_router,
        paid_first=paid_first,
    )


def _gateway(
    models: ModelsConfig,
    keys: Mapping[str, str | None],
    limits: Limits,
    budget: Budget,
    alert_store: AlertStore,
    alerter: Alerter,
    event_log: EventLog,
    *,
    record_calls: bool = False,
    wrap_router: Callable[[ModelRouter], ModelRouter] | None = None,
    paid_first: bool = False,
) -> ModelGateway:
    from rag_core.adapters.litellm_models import LiteLLMModels
    from rag_core.services.alerts import Alerts

    router: ModelRouter = LiteLLMModels(models, keys, limits.breaker_cooldown)
    return ModelGateway(
        models,
        router if wrap_router is None else wrap_router(router),
        budget,
        Alerts(alert_store, alerter, limits),
        event_log,
        limits,
        record_calls=record_calls,
        paid_first=paid_first,
    )


def rerank_chain(gateway: ModelGateway, local: list[Reranker]) -> list[Reranker]:
    """The remote level when the `rerank` stage has entries, then the local ones (ADR 0009)."""
    from rag_core.services.gateway_reranker import GatewayReranker

    remote: list[Reranker] = [GatewayReranker(gateway)] if gateway.config.stage("rerank").chain else []
    return [*remote, *local]


def build_tracer(api_key: str | None, project: str | None, endpoint: str | None) -> "LangSmithTracer":
    """LangSmith's tracer: it sends runs only when `api_key` is set, and is a no-op otherwise."""
    from rag_core.adapters.langsmith_tracer import LangSmithTracer

    return LangSmithTracer(api_key, project, endpoint)
