"""AC2 and AC4: the API loads the domain chosen by DOMAIN and refuses to start on bad settings."""

import asyncio
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from rag_api import main
from rag_api.main import create_app
from rag_api.settings import PUBLISHED_LOCAL_CANARY, PUBLISHED_LOCAL_DB_PASSWORD, PUBLISHED_LOCAL_SEED
from rag_core.adapters import ollama
from rag_core.adapters.factory import ConfigError
from rag_core.adapters.fake_embedder import HashEmbedder
from rag_core.adapters.langsmith_tracer import CLOSE_MIN_S
from rag_core.adapters.postgres import open_checkpoint_pool
from rag_core.agent import memory
from rag_core.background import CANCEL_WAIT_S
from rag_core.domain import DomainError, load_prompts
from rag_core.models_config import config_version, load_models
from rag_core.ports import GatewayStateRow
from rag_core.services.gateway import SHUTDOWN_DRAIN_S
from rag_core.services.status import StatusReporter
from structlog.testing import capture_logs

from tests.conftest import PRODUCTION, ROOT, TEST_CANARY, DomainFactory, api_settings, with_domains
from tests.fakes.turnstile import PASS_SECRET

SLOW_WARM_UP_S = 60  # far past any test: only a cancel ends it
SHORT_SETUP_S = 0.1  # the checkpoint setup's timeout in the test, against the minute in production
STUCK_WRITE_S = 60  # far past any test: only the stop's cancel ends it
WRITE_STARTED_WAIT_S = 10
STOP_SLACK_S = 0.5  # scheduling on a loaded machine, on top of the stop's bound and its cancel wait
SHORT_WARM_UP_S = 0.2  # the warm-ups' bounds in the test, against 5 s (tools), 15 s (suggestions)


class _HungEmbedder:
    """An embedder whose call never returns: only a cancel ends it."""

    tag = "hung"

    def __init__(self) -> None:
        self.cancelled = False

    async def embed(self, texts: list[str]) -> list[list[float]]:
        try:
            await asyncio.sleep(SLOW_WARM_UP_S)
        except asyncio.CancelledError:
            self.cancelled = True
            raise
        raise AssertionError("the sleep outlasted the test")


class _RecordingEmbedder:
    tag = "recording"

    def __init__(self) -> None:
        self.batches: list[int] = []
        self.inner = HashEmbedder()

    async def embed(self, texts: list[str]) -> list[list[float]]:
        self.batches.append(len(texts))
        return await self.inner.embed(texts)


def _start(env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    base = {
        # MODELS_FILE: a sourced infra/.env's would start the API on the paid chains.
        k: v
        for k, v in os.environ.items()
        if k not in ("DATABASE_URL", "DOMAIN", "APP_ENV", "LOG_LEVEL", "MODELS_FILE")
    }
    return subprocess.run(
        [sys.executable, "-m", "rag_api"],
        env={
            **base,
            "PORT": "0",
            "APP_ENV": "local",
            "TURNSTILE_SECRET": PASS_SECRET,
            "SALT_SEED": "test-seed-" * 4,
            "CANARY": TEST_CANARY,
            "GUARD_CLASSIFIER": "fake",
            **env,
        },
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_loads_the_domain_chosen_by_domain(database_url: str) -> None:
    app = create_app(api_settings(database_url))
    assert app.state.domain.name == "zorzo"
    assert tuple(app.state.domain.languages) == ("en", "pt")


def test_refuses_a_missing_domain(database_url: str) -> None:
    with pytest.raises(DomainError, match="domain_missing"):
        create_app(api_settings(database_url, domain="missing"))
    result = _start({"DATABASE_URL": database_url, "DOMAIN": "missing"})
    assert result.returncode != 0
    assert "domain_missing" in result.stderr


def test_stops_without_database_url() -> None:
    result = _start({"DOMAIN": "zorzo"})
    assert result.returncode != 0
    assert "database_url" in result.stderr.lower()


def test_refuses_a_malformed_database_url_without_printing_it() -> None:
    result = _start({"DOMAIN": "zorzo", "DATABASE_URL": "mysql://user:s3cret-pw@db/x"})
    assert result.returncode == 1
    assert "refusing to start" in result.stderr
    assert "s3cret-pw" not in result.stderr


def test_stops_on_an_invalid_domain_config(database_url: str, tmp_path: Path) -> None:
    package = tmp_path / "domain_broken"
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / "domain.yaml").write_text("name: broken\nunexpected: field\n")
    result = _start({"DATABASE_URL": database_url, "DOMAIN": "broken", **with_domains(tmp_path)})
    assert result.returncode != 0
    assert "invalid domain config" in result.stderr


def test_stops_on_a_text_search_configuration_postgres_lacks(
    database_url: str, make_domain: DomainFactory
) -> None:
    # F01-T14 AC3: the full-text search of that language would fail on every question.
    name = make_domain(
        "klingon",
        {
            "domain.yaml": (
                "name: klingon\nlanguages: {en: english, es: klingon}\n"
                "language_names: {en: English, es: Klingon}\ndocument_kinds: [manual]\n"
            )
        },
        from_sample=True,
    )
    result = _start({"DATABASE_URL": database_url, "DOMAIN": name, **with_domains(make_domain.folder)})
    assert result.returncode != 0
    assert "klingon" in result.stderr


@pytest.mark.parametrize(
    ("url", "accepted"),
    [
        ("postgresql+psycopg://u:p@db:5432/x", True),
        ("postgresql:///x?host=/var/run/postgresql", True),
        ("postgresql://u:pa#ss@db:5432/x", False),
        ("db:5432/x", False),
    ],
)
def test_validates_the_database_url(url: str, accepted: bool) -> None:
    try:
        api_settings(url)
    except ValidationError:
        assert not accepted
    else:
        assert accepted


def test_refuses_an_unreadable_limits_file(database_url: str, tmp_path: Path) -> None:
    bad = tmp_path / "limits.yaml"
    bad.write_text("ping_interval: [10\n")
    result = _start({"DOMAIN": "zorzo", "DATABASE_URL": database_url, "LIMITS_FILE": str(bad)})
    assert result.returncode == 1
    assert "refusing to start" in result.stderr


def test_refuses_a_turnstile_test_secret_in_production(database_url: str) -> None:
    with pytest.raises(ValidationError, match="test secret"):
        api_settings(database_url, app_env="production")


def test_refuses_the_published_salt_seed_in_production(database_url: str) -> None:
    with pytest.raises(ValidationError, match="SALT_SEED"):
        api_settings(
            database_url,
            app_env="production",
            turnstile_secret="0x4AAAAAAAreal-looking-secret",
            salt_seed="local-salt-seed-change-me-0123456789",
        )


@pytest.mark.parametrize(
    ("setting", "variable"),
    [
        ("openrouter_api_key", "OPENROUTER_API_KEY"),
        ("google_ai_api_key", "GOOGLE_AI_API_KEY"),
        ("groq_api_key", "GROQ_API_KEY"),
    ],
)
def test_refuses_a_provider_without_its_key_in_production(
    database_url: str, setting: str, variable: str
) -> None:
    settings = api_settings(database_url, **{**PRODUCTION, setting: None})
    with pytest.raises(ConfigError, match=variable):
        create_app(settings)
    assert create_app(api_settings(database_url, **PRODUCTION)).state.gateway  # with the key, it starts


@pytest.mark.parametrize(
    "provider",
    [
        "{base_url: https://integrate.api.NVIDIA.com/v1, key_env: GROQ_API_KEY}",  # the host names NVIDIA
        "{base_url: https://llm.example.com/v1, key_env: NVIDIA_API_KEY}",  # the key is NVIDIA's
    ],
)
def test_refuses_an_nvidia_provider_in_production(database_url: str, tmp_path: Path, provider: str) -> None:
    # NVIDIA's hosted trial is for tests and evals only (ADR 0017); MODELS_FILE may point anywhere.
    text = (ROOT / "config/models.yaml").read_text()
    text = text.replace("providers:\n", f"providers:\n  trial: {provider}\n", 1)
    judge = "  judge:  # verify\n    max_tokens: 300\n    chain:\n"
    text = text.replace(judge, f'{judge}      - {{provider: trial, model: "some/model"}}\n', 1)
    models_file = tmp_path / "models.yaml"
    models_file.write_text(text)
    # Keys set, so the refusal is not the missing-key one.
    keys = {"groq_api_key": "test-groq-key", "nvidia_api_key": "test-nvidia-key"}
    with pytest.raises(ConfigError, match="provider trial: NVIDIA"):
        create_app(api_settings(database_url, **{**PRODUCTION, **keys, "models_file": models_file}))
    assert create_app(api_settings(database_url, models_file=models_file)).state.gateway  # locally it starts


@pytest.mark.parametrize(
    "url",
    [
        "postgresql://zorzo:zorzo@localhost:5432/zorzo",
        "postgresql://localhost:5432/zorzo?password=zorzo",
        "postgresql://zorzo:z%6Frzo@localhost:5432/zorzo",  # percent-encoded: the password is `zorzo`
    ],
)
def test_refuses_the_published_database_password_in_production(url: str) -> None:
    with pytest.raises(ValidationError, match="database password"):
        api_settings(url, **{**PRODUCTION, "database_url": url})


def test_the_guarded_database_password_is_the_published_example() -> None:
    root = Path(__file__).resolve().parents[2]
    assert f"POSTGRES_PASSWORD={PUBLISHED_LOCAL_DB_PASSWORD}\n" in (root / "infra/.env.example").read_text()


def test_refuses_production_without_telegram(database_url: str) -> None:
    with pytest.raises(ValidationError, match="TELEGRAM"):
        api_settings(database_url, **{**PRODUCTION, "telegram_chat_id": None})


def test_local_profile_loads_models_local_yaml(database_url: str) -> None:
    app = create_app(api_settings(database_url, models_file=None))
    models = load_models(ROOT / "config/models.local.yaml")
    assert app.state.gateway.config == models
    # The prompts as the domain package loads them: the canary the app adds to its own copy never counts.
    prompts = load_prompts("zorzo", app.state.intents)
    assert app.state.prompts != prompts
    assert app.state.model_config_version == config_version(
        models, app.state.limits, prompts, app.state.intents
    )


def test_refuses_an_invalid_models_file(database_url: str, tmp_path: Path) -> None:
    bad = tmp_path / "models.yaml"
    bad.write_text("providers: {}\nstages: {}\n")
    result = _start({"DOMAIN": "zorzo", "DATABASE_URL": database_url, "MODELS_FILE": str(bad)})
    assert result.returncode == 1
    assert "refusing to start" in result.stderr


def test_the_guarded_seed_is_the_published_example() -> None:
    root = Path(__file__).resolve().parents[2]
    assert f"SALT_SEED={PUBLISHED_LOCAL_SEED}\n" in (root / "infra/.env.example").read_text()
    # Every seed AGENTS.md gives is the guarded one; a `<placeholder>` is not a seed.
    seeds = re.findall(r"SALT_SEED=([^\s`|<]+)", (root / "apps/api/AGENTS.md").read_text())
    assert seeds and set(seeds) == {PUBLISHED_LOCAL_SEED}


def test_the_canary_is_required_and_real_in_production(database_url: str) -> None:
    result = _start({"DOMAIN": "zorzo", "DATABASE_URL": database_url, "CANARY": ""})
    assert result.returncode != 0 and "canary" in result.stderr.lower()
    for bad in ("short-canary", "a canary with spaces that is quite long enough ok", "_" * 40 + "a1"):
        with pytest.raises(ValidationError, match=r"(?i)canary"):
            api_settings(database_url, canary=bad)
    with pytest.raises(ValidationError, match=r"(?i)canary"):
        api_settings(database_url, **{**PRODUCTION, "canary": PUBLISHED_LOCAL_CANARY})
    assert api_settings(database_url, **PRODUCTION).canary.get_secret_value().startswith("a-production")


def test_the_guarded_canary_is_the_published_example() -> None:
    root = Path(__file__).resolve().parents[2]
    assert f"CANARY={PUBLISHED_LOCAL_CANARY}\n" in (root / "infra/.env.example").read_text()
    canaries = re.findall(r"CANARY=([^\s`|<]+)", (root / "apps/api/AGENTS.md").read_text())
    assert canaries and set(canaries) == {PUBLISHED_LOCAL_CANARY}


def test_the_fake_classifier_is_refused_outside_local(database_url: str) -> None:
    with pytest.raises(ConfigError, match="GUARD_CLASSIFIER"):
        create_app(api_settings(database_url, **{**PRODUCTION, "guard_classifier": "fake"}))


def test_stops_on_a_bad_examples_file(database_url: str, make_domain: DomainFactory) -> None:
    name = make_domain("badexamples", {"examples.yaml": "- {id: x, lang: xx, text: Hi}\n"}, from_sample=True)
    result = _start({"DATABASE_URL": database_url, "DOMAIN": name, **with_domains(make_domain.folder)})
    assert result.returncode != 0
    assert "examples" in result.stderr


def test_the_api_embeds_the_domains_examples_at_startup(database_url: str) -> None:
    app = create_app(api_settings(database_url))
    assert [e.id for e in app.state.suggestions.examples][:2] == ["en-experience", "en-aws"]


class _BrokenClassifier:
    def warm(self) -> None:
        raise ConfigError("guard_model_mismatch")


def test_a_failed_classifier_warm_up_cancels_the_others_before_the_database_closes(database_url: str) -> None:
    app = create_app(api_settings(database_url))
    order: list[str] = []
    db_close = app.state.db.close

    async def slow_warm() -> None:
        try:
            await asyncio.sleep(SLOW_WARM_UP_S)
        except asyncio.CancelledError:
            order.append("warm_up_cancelled")
            raise

    async def close() -> None:
        order.append("database_closed")
        await db_close()

    app.state.classifier = _BrokenClassifier()
    app.state.suggestions.warm = slow_warm
    app.state.db.close = close
    with pytest.raises(ConfigError, match="guard_model_mismatch"), TestClient(app):
        pass
    assert order == ["warm_up_cancelled", "database_closed"]


def test_shutdown_closes_the_checkpoint_pool_within_its_own_bound(
    database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """F01-T07: the checkpoint pool waits `CHECKPOINT_POOL_CLOSE_S` for its workers, not psycopg_pool's 5 s,
    so it closes before the `SHUTDOWN_DRAIN_S` drains within Docker's 10 s."""
    timeouts: list[float] = []

    async def recording_open(url: str) -> Any:
        pool = await open_checkpoint_pool(url)
        close = pool.close

        async def recording_close(timeout: float = 5.0) -> None:
            timeouts.append(timeout)
            await close(timeout)

        pool.close = recording_close  # type: ignore[method-assign]
        return pool

    monkeypatch.setattr(main, "open_checkpoint_pool", recording_open)
    with TestClient(create_app(api_settings(database_url))):
        pass
    assert timeouts == [main.CHECKPOINT_POOL_CLOSE_S]
    assert main.CHECKPOINT_POOL_CLOSE_S < SHUTDOWN_DRAIN_S


def test_the_trace_writes_get_part_of_the_shutdown_drain() -> None:
    # `_close_traces` gives the writes `SHUTDOWN_DRAIN_S - CLOSE_MIN_S`; at zero they'd be cancelled at once.
    assert SHUTDOWN_DRAIN_S > CLOSE_MIN_S


def test_a_hung_checkpoint_setup_stops_the_api_after_its_timeout(
    database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def hung_setup(conn: object) -> None:
        await asyncio.sleep(SLOW_WARM_UP_S)

    monkeypatch.setattr(memory, "setup", hung_setup)
    monkeypatch.setattr(main, "CHECKPOINT_SETUP_S", SHORT_SETUP_S)
    app = create_app(api_settings(database_url))
    with capture_logs() as logs, pytest.raises(TimeoutError), TestClient(app):
        pass
    assert {"event": "checkpoint_setup_timed_out", "log_level": "error", "timeout_s": SHORT_SETUP_S} in logs


def test_a_stalled_database_ends_the_tools_warm_up_at_its_bound_and_startup_goes_on(
    database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """F02-T36 AC3: a corpus read that never returns (a lock held on `corpus_versions`) is inside the
    warm-up's bound, so the tools start cold and the API serves."""
    warmed: list[object] = []
    took: list[float] = []

    async def stalled_active_corpus() -> None:
        await asyncio.sleep(SLOW_WARM_UP_S)

    async def recording_warm(*args: object) -> None:
        warmed.append(args)

    warm_tools = main._warm_tools

    async def timed_warm_tools(app: Any) -> None:
        started = time.monotonic()
        await warm_tools(app)
        took.append(time.monotonic() - started)

    monkeypatch.setattr(main, "TOOLS_WARM_UP_S", SHORT_WARM_UP_S)
    monkeypatch.setattr(main, "_warm_tools", timed_warm_tools)
    app = create_app(api_settings(database_url))
    app.state.vector_store.active_corpus = stalled_active_corpus
    app.state.tools.warm = recording_warm
    with capture_logs() as logs, TestClient(app) as client:
        assert client.get("/api/healthz").status_code == 200
    [elapsed] = took
    assert elapsed <= SHORT_WARM_UP_S + STOP_SLACK_S
    assert warmed == []
    assert {"event": "tools_warmup_failed", "log_level": "warning", "error": "TimeoutError"} in logs


def test_a_hung_embed_ends_the_suggestions_warm_up_at_its_bound_and_startup_goes_on(
    database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """F05-T19 AC1: an embed that never returns is cut at the warm-up's bound, so the API serves."""
    took: list[float] = []
    warm_suggestions = main._warm_suggestions

    async def timed_warm_suggestions(app: Any) -> None:
        started = time.monotonic()
        await warm_suggestions(app)
        took.append(time.monotonic() - started)

    monkeypatch.setattr(main, "SUGGESTIONS_WARM_UP_S", SHORT_WARM_UP_S)
    monkeypatch.setattr(main, "_warm_suggestions", timed_warm_suggestions)
    app = create_app(api_settings(database_url))
    hung = _HungEmbedder()
    app.state.suggestions.embedder = hung
    with capture_logs() as logs, TestClient(app) as client:
        assert client.get("/api/healthz").status_code == 200
    [elapsed] = took
    assert elapsed <= SHORT_WARM_UP_S + STOP_SLACK_S
    assert hung.cancelled is True
    assert {"event": "suggestions_warmup_failed", "log_level": "warning", "error": "TimeoutError"} in logs


def test_the_suggestions_warm_up_ends_before_the_ollama_clients_timeout() -> None:
    assert main.TOOLS_WARM_UP_S <= main.SUGGESTIONS_WARM_UP_S < ollama.TIMEOUT_S


def test_a_working_embed_warms_the_suggestions_at_startup(database_url: str) -> None:
    """F05-T19 AC2: the examples are embedded once at startup, in one call, with no failure logged."""
    app = create_app(api_settings(database_url))
    recording = _RecordingEmbedder()
    app.state.suggestions.embedder = recording
    with capture_logs() as logs, TestClient(app):
        pass
    assert recording.batches == [len(app.state.suggestions.examples)]
    assert not [entry for entry in logs if entry["event"] == "suggestions_warmup_failed"]


def test_the_status_reporters_stop_waits_at_most_its_bound_for_a_stuck_write(
    database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """F02-T07: a gateway state write stuck at shutdown (a database that stopped answering) is cancelled after
    `STATUS_STOP_S`, so the closes after it keep their own drain within Docker's 10 s."""
    writing = threading.Event()
    stops: list[float] = []

    class StuckStore:
        def __init__(self, db: object) -> None:
            pass

        async def write(self, row: GatewayStateRow) -> None:
            writing.set()
            await asyncio.sleep(STUCK_WRITE_S)

    timed_stop = StatusReporter.stop

    async def stop(self: StatusReporter, timeout: float) -> None:
        started = time.monotonic()
        await timed_stop(self, timeout)
        stops.append(time.monotonic() - started)

    monkeypatch.setattr(main, "PostgresStatusStore", StuckStore)
    monkeypatch.setattr(StatusReporter, "stop", stop)
    with TestClient(create_app(api_settings(database_url))):
        assert writing.wait(WRITE_STARTED_WAIT_S), "the reporter never wrote"
    [took] = stops
    assert took <= main.STATUS_STOP_S + CANCEL_WAIT_S + STOP_SLACK_S
    assert main.STATUS_STOP_S < SHUTDOWN_DRAIN_S
