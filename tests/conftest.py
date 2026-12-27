"""Shared fixtures: test databases migrated by Django.

The migrations run once per test process (one per pytest-xdist worker, or the single process of a serial
run) into a template database; each test database is a copy of it (`CREATE DATABASE … TEMPLATE`), which
takes milliseconds instead of a Django run.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import psycopg
import pytest
import yaml
from fastapi import FastAPI
from psycopg import sql
from psycopg.types.json import Jsonb
from rag_api.main import create_app
from rag_api.settings import ApiSettings
from rag_api.wiring import wire_tools
from rag_core.adapters.factory import build_gateway
from rag_core.adapters.litellm_models import LiteLLMModels
from rag_core.adapters.turnstile import TurnstileBotCheck
from rag_core.limits import Limits
from rag_core.models_config import ModelsConfig
from rag_core.ports import SearchHit
from rag_core.services import retrieval
from rag_core.services.gateway import ModelGateway
from sqlalchemy import make_url

from tests.fakes.alerter import RecordingAlerter
from tests.fakes.openrouter import FakeOpenRouter, default_tool_step
from tests.fakes.s3 import S3Server, S3Tls, make_tls
from tests.fakes.server import stop_all
from tests.fakes.turnstile import PASS_SECRET, FakeSiteverify

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "domains" / "zorzo" / "src" / "domain_zorzo" / "corpus"  # the zorzo domain's own corpus
# A test that shrinks ANSWER_RESERVE shrinks TIMEOUT_JUDGE and VERIFY_RESERVE under it: startup refuses a
# reserve not longer than the judge's timeout, or a verification reserve past it (F02-T30).
JUDGE_SHARE_OF_RESERVE = 0.5
TEST_CANARY = "test-canary-0123456789abcdefghijklmnopqrstuv"  # what the API under test puts in its prompts
# Test-only domain packages (`domain_<name>`), importable once this folder is on the path.
FIXTURE_DOMAINS = ROOT / "tests/fixtures/domains"
ADMIN_URL = os.environ.get("TEST_DATABASE_ADMIN_URL", "postgresql://zorzo:zorzo@localhost:5432/postgres")
# A Portuguese twin of the fixture corpus's `faq-en`, added for the mirrored-document tests only.
FAQ_PT = """---
doc_key: faq-pt
title: Perguntas frequentes
kind: faq
lang: pt
authority: 3
source_url: https://zorzo.dev.br/dash/sources#faq-pt
updated: 2026-11-20
reviewed_by_owner: true
---
# Perguntas frequentes

## Nuvem

Na nuvem ele trabalhou com serviços da AWS.
"""
# F04-T09: a corpus post pair in a series, as zorzo-site's blog reads it; its body starts below the title.
NOTES_ON_THE_SITE = {
    "notes-on-the-site-en.md": """---
doc_key: notes-on-the-site-en
title: Notes on the site
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/notes-on-the-site/
updated: 2026-12-09
reviewed_by_owner: true
series: A fixture series
part: 1
---
# The gate

Every question passes the gate before it reaches a model: the bot check, then the rate limit.

# The answer

The answer cites the passages it was drafted from, and a judge checks each claim.
""",
    "notes-on-the-site-pt.md": """---
doc_key: notes-on-the-site-pt
title: Notas sobre o site
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/notes-on-the-site/
updated: 2026-12-09
reviewed_by_owner: true
series: Uma série de teste
part: 1
---
# O portão

Toda pergunta passa pelo portão antes de chegar a um modelo: a verificação de robô, depois o limite de taxa.

# A resposta

A resposta cita os trechos de onde foi redigida, e um juiz confere cada afirmação.
""",
}
# The data bucket a production-mode ingest publishes to (moto), and the R2 values a sourced env file may hold.
DATA_BUCKET = "zorzo-data"
R2_VARIABLES = frozenset(
    {
        "DATA_PUBLISHER",
        "R2_ENDPOINT",
        "DATA_BUCKET",
        "R2_DATA_WRITER_ACCESS_KEY_ID",
        "R2_DATA_WRITER_SECRET_ACCESS_KEY",
        "AWS_CA_BUNDLE",
    }
)
# Names more services than the twin does, so `faq-en` has the better fused hit: only the question's language
# keeps `faq-pt`.
QUESTION_PT = "Ele usou quais serviços da AWS: Lambda, API Gateway, DynamoDB, Kinesis, SQS ou S3?"


def _url_for(name: str) -> str:
    return make_url(ADMIN_URL).set(database=name).render_as_string(hide_password=False)


_template: str | None = None


def _migrated_template() -> str:
    """The session's template database, created and migrated on first use."""
    global _template
    if _template is None:
        name = f"zorzo_tmpl_{uuid.uuid4().hex[:12]}"
        with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
            conn.execute(f'CREATE DATABASE "{name}"')
        subprocess.run(
            [sys.executable, str(ROOT / "apps/dashboard/manage.py"), "migrate", "--noinput"],
            check=True,
            env={**os.environ, "DATABASE_URL": _url_for(name), "APP_ENV": "local"},
            capture_output=True,
        )
        _template = name
    return _template


def pytest_sessionfinish() -> None:
    if _corpus_template is not None:
        drop_database(_url_for(_corpus_template))
    if _corpus_data is not None:
        shutil.rmtree(_corpus_data, ignore_errors=True)
    if _template is not None:
        drop_database(_url_for(_template))


def create_migrated_database() -> str:
    """A fresh database with the Django migrations applied; returns its URL."""
    name = f"zorzo_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        conn.execute(f'CREATE DATABASE "{name}" TEMPLATE "{_migrated_template()}"')
    return _url_for(name)


_corpus_template: str | None = None
_corpus_data: Path | None = None


def _fixture_corpus_template() -> str:
    """The session's template of a database with the fixture corpus ingested and active, made on first use
    from a copy of the migrated template (one ingest for every test that needs it)."""
    global _corpus_template, _corpus_data
    if _corpus_template is None:
        url = create_migrated_database()
        _corpus_data = Path(tempfile.mkdtemp(prefix="zorzo-corpus-data-"))
        ingest_fixture_corpus(url, _corpus_data)
        _corpus_template = str(make_url(url).database)
    return _corpus_template


def create_corpus_database() -> str:
    """A database with the fixture corpus ingested and active, copied from the session's one ingest; returns
    its URL."""
    name = f"zorzo_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        conn.execute(f'CREATE DATABASE "{name}" TEMPLATE "{_fixture_corpus_template()}"')
    return _url_for(name)


def create_empty_database() -> str:
    """A database with no table, as a rebuilt server's; returns its URL."""
    name = f"zorzo_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        conn.execute(f'CREATE DATABASE "{name}"')
    return _url_for(name)


def copy_database(template_url: str) -> str:
    """A new database copied from the one at `template_url` (no session may be connected to it); returns its
    URL."""
    name = f"zorzo_test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        conn.execute(f'CREATE DATABASE "{name}" TEMPLATE "{make_url(template_url).database}"')
    return _url_for(name)


def drop_database(url: str) -> None:
    name = make_url(url).database
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        conn.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


def with_domains(domains_dir: Path | None) -> dict[str, str]:
    """`PYTHONPATH` with `domains_dir` put before the inherited one, or nothing to change."""
    if domains_dir is None:
        return {}
    return {"PYTHONPATH": os.pathsep.join(filter(None, [str(domains_dir), os.environ.get("PYTHONPATH")]))}


def run_ingest(
    url: str,
    data_dir: Path,
    *args: str,
    app_env: str = "local",
    embedder: str = "fake",
    domain: str = "zorzo",
    domains_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """The real ingest command (fake embedder by default) against the given database; `domains_dir` puts a
    folder of test domain packages on the path; `env` is laid over the command's environment last. A
    production run needs an R2 publisher in `env`: `run_ingest_in_production`."""
    path = with_domains(domains_dir)
    return subprocess.run(
        [sys.executable, "-m", "rag_ingest", *args],
        cwd=ROOT,
        env={
            # A sourced infra/.env's MODELS_FILE would point the gated activation at the paid chains, and its
            # R2 values at the real buckets.
            **{k: v for k, v in os.environ.items() if k != "MODELS_FILE" and k not in R2_VARIABLES},
            "DATABASE_URL": url,
            "APP_ENV": app_env,
            "DOMAIN": domain,
            "EMBEDDER": embedder,
            # Nothing listens here: with EMBEDDER=ollama, embedding fails at once.
            "OLLAMA_URL": "http://127.0.0.1:9",
            "DATA_DIR": str(data_dir),
            **path,
            **(env or {}),
        },
        capture_output=True,
        text=True,
        timeout=120,
    )


@pytest.fixture(scope="session")
def s3_tls(tmp_path_factory: pytest.TempPathFactory) -> S3Tls:
    """The TLS certificate of moto's S3 server, made once per session in pytest's temporary folder."""
    return make_tls(tmp_path_factory.mktemp("s3-tls"))


def run_ingest_in_production(
    tls: S3Tls, url: str, data_dir: Path, *args: str, env: Mapping[str, str] | None = None, **options: Any
) -> subprocess.CompletedProcess[str]:
    """`run_ingest` with `APP_ENV=production`, which publishes only to R2 over `https` (F05-T04): to moto's S3
    server over TLS, started for the run (owner's decision, 2026-12-26)."""
    with S3Server([DATA_BUCKET], tls=tls) as s3:
        r2 = {"DATA_PUBLISHER": "r2", "DATA_BUCKET": DATA_BUCKET, **s3.env("R2_DATA_WRITER")}
        return run_ingest(url, data_dir, *args, app_env="production", env={**r2, **(env or {})}, **options)


def run_evals(
    url: str,
    fake: FakeOpenRouter,
    folder: Path,
    *args: str,
    evals: Mapping[str, object] | None = None,
    domain: str = "zorzo",
    domains_dir: Path | None = None,
    module: str = "rag_evals",
    models_file: Path = ROOT / "tests/fixtures/models.test.yaml",
    env: Mapping[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """The real eval command (or `module`, the probe) against the given database, with the fake embedder,
    reranker and classifier, and every model (the eval judge too) on the fake provider server; `evals`
    replaces keys of the test eval config, and `models_file` is the models config (`MODELS_FILE`). The configs
    are written to `folder` with the server's address; `domains_dir` puts a folder of test domain packages on
    the path; `env` is laid over the command's environment last."""
    path = with_domains(domains_dir)
    models = yaml.safe_load(models_file.read_text())
    models["providers"]["openrouter"]["base_url"] = fake.serve()
    config = {**yaml.safe_load((ROOT / "tests/fixtures/evals.test.yaml").read_text()), **(evals or {})}
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "models.yaml").write_text(yaml.safe_dump(models))
    (folder / "evals.yaml").write_text(yaml.safe_dump(config))
    return subprocess.run(
        [sys.executable, "-m", module, *args],
        cwd=ROOT,
        env={
            **os.environ,
            "DATABASE_URL": url,
            "APP_ENV": "local",
            "DOMAIN": domain,
            "EMBEDDER": "fake",
            "RERANKER": "fake",
            "GUARD_CLASSIFIER": "fake",
            "OLLAMA_URL": "http://127.0.0.1:9",
            "MODELS_FILE": str(folder / "models.yaml"),
            "EVALS_FILE": str(folder / "evals.yaml"),
            "OPENROUTER_API_KEY": "test-key",
            **path,
            **(env or {}),
        },
        capture_output=True,
        text=True,
        timeout=300,
    )


class DomainFactory:
    """Builds throwaway `domain_<name>` packages in `folder`, which is on the import path for the test (and
    can be passed as `PYTHONPATH` to a subprocess); each package's import is dropped after the test."""

    def __init__(self, folder: Path, request: pytest.FixtureRequest) -> None:
        self.folder = folder
        self._request = request

    def __call__(
        self, name: str, texts: Mapping[str, str] | None = None, *, from_sample: bool = False
    ) -> str:
        """An empty package, or a copy of the `sample` test domain, with the given files (`__` in a key
        stands for `/`, e.g. `prompts__route.md`); returns the domain name."""
        package = self.folder / f"domain_{name}"  # one package per name: imports are cached by name
        if from_sample:
            shutil.copytree(FIXTURE_DOMAINS / "domain_sample", package)
        else:
            package.mkdir()
            (package / "__init__.py").write_text("")
        for relative, text in (texts or {}).items():
            path = package / relative.replace("__", "/")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        self._request.addfinalizer(lambda: sys.modules.pop(f"domain_{name}", None))
        return name


@pytest.fixture
def make_domain(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> DomainFactory:
    folder = tmp_path / "domains"
    folder.mkdir()
    monkeypatch.syspath_prepend(str(folder))
    return DomainFactory(folder, request)


CORE = ROOT / "packages/core/src/rag_core"


def named_in_core(names: set[str]) -> dict[str, list[str]]:
    """The given names written as a quoted string in a core source file, by file."""
    found: dict[str, list[str]] = {}
    for path in CORE.rglob("*.py"):
        text = path.read_text()
        hits = sorted(n for n in names if re.search(rf"[\"']{re.escape(n)}[\"']", text))
        if hits:
            found[str(path.relative_to(CORE))] = hits
    return found


def json_line(stdout: str, key: str) -> dict[str, Any]:
    """The payload of the last stdout line shaped `{"<key>": {...}}` (`summary`, `probe`), or `{}` if none."""
    lines = [x for x in stdout.splitlines() if x.startswith(f'{{"{key}"')]
    payload: dict[str, Any] = json.loads(lines[-1])[key] if lines else {}
    return payload


def ingest_candidate(url: str, data_dir: Path, source: Path) -> int:
    """Ingest a corpus folder as a candidate (fake embedder); returns its version."""
    result = run_ingest(url, data_dir, "--source", str(source))
    assert result.returncode == 0, result.stdout + result.stderr
    return int(json_line(result.stdout, "summary")["version"])


def ingest_fixture_corpus(url: str, data_dir: Path) -> None:
    """Ingest and activate the fixture corpus (spec, seam 1)."""
    result = run_ingest(url, data_dir, "--source", str(ROOT / "tests/fixtures/corpus"), "--activate")
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.fixture(scope="session")
def corpus_database() -> Iterator[str]:
    """A database with the fixture corpus ingested and active (spec, seam 1)."""
    url = create_corpus_database()
    yield url
    drop_database(url)


def fixture_corpus_database(
    tmp_path: Path, added: Mapping[str, str], change: Callable[[Path], None] | None = None
) -> str:
    """A new database with the fixture corpus plus the `added` files (by name), the copy optionally changed
    by `change` (given its folder), ingested and active. The caller drops it."""
    source = tmp_path / "corpus"
    shutil.copytree(ROOT / "tests/fixtures/corpus", source)
    for name, text in added.items():
        (source / name).write_text(text)
    if change is not None:
        change(source)
    url = create_migrated_database()
    result = run_ingest(url, tmp_path / "data", "--source", str(source), "--activate")
    assert result.returncode == 0, result.stdout + result.stderr
    return url


@pytest.fixture
def mirrored_database(tmp_path: Path) -> Iterator[str]:
    """The fixture corpus plus a Portuguese twin of `faq-en`, ingested and active."""
    url = fixture_corpus_database(tmp_path, {"faq-pt.md": FAQ_PT})
    yield url
    drop_database(url)


def found_keys(client: Any, url: str, question: str, lang: str | None = None) -> set[str]:
    """The documents the app under `client` finds for `question` in its active corpus, searched with `lang`;
    with none, the best hit picks the version kept of a mirrored document."""
    state = client.app.state

    async def hits() -> list[SearchHit]:
        corpus = await state.vector_store.active_corpus()
        assert corpus is not None
        return await retrieval.search(
            question,
            corpus.version,
            embedder=state.embedder,
            store=state.vector_store,
            limits=state.limits,
            lang=lang,
        )

    keys = doc_keys_by_chunk(url)
    return {keys[hit.id] for hit in client.portal.call(hits)}


def doc_keys_by_chunk(url: str) -> dict[int, str]:
    with psycopg.connect(url) as conn:
        rows = conn.execute("SELECT c.id, d.doc_key FROM chunks c JOIN documents d ON d.id = c.document_id")
        return {int(r[0]): str(r[1]) for r in rows}


def document_chunk_ids(url: str, doc_key: str) -> list[int]:
    """The chunk ids of a document of the active version, in order."""
    with psycopg.connect(url) as conn:
        rows = conn.execute(
            "SELECT c.id FROM chunks c JOIN documents d ON d.id = c.document_id "
            "JOIN corpus_versions v ON v.version = c.corpus_version "
            "WHERE d.doc_key = %s AND v.status = 'active' ORDER BY c.id",
            (doc_key,),
        ).fetchall()
    return [int(r[0]) for r in rows]


@pytest.fixture(autouse=True)
def _empty_answer_cache(request: pytest.FixtureRequest) -> Iterator[None]:
    """The fixture corpus database is shared by the session and its tests reuse the same questions, so an
    answer one test stored would turn the next one's answer into a hit (F01-T09)."""
    if "corpus_database" not in request.fixturenames:
        yield
        return
    url = request.getfixturevalue("corpus_database")
    reset_tables(url, "answer_cache")
    yield
    reset_tables(url, "answer_cache")


def wait_for_cache_writes(client: Any) -> None:
    """Returns once the end-of-request writes of the app under `client` have ended: the trace and, with it,
    the answer cache entry."""
    client.portal.call(client.app.state.trace_writes.drain)


# Settings that pass every production check (secrets, alerts, models), for tests that need production.
PRODUCTION: dict[str, Any] = {
    "app_env": "production",
    # Not the local password; `create_app` never connects, so it needs no database behind it.
    "database_url": "postgresql://zorzo:a-production-db-password@localhost:5432/zorzo",
    "turnstile_secret": "0x4AAAAAAAreal-looking-secret",
    "salt_seed": "a-production-seed-that-is-long-enough",
    "telegram_bot_token": "123:abc",
    "telegram_chat_id": "42",
    "models_file": ROOT / "config/models.yaml",
    "embedder": "ollama",
    "reranker": "local",
    "guard_classifier": "prompt_guard",
    "canary": "a-production-canary-that-is-long-enough-0123",
    "google_ai_api_key": "test-google-key",  # config/models.yaml has Google entries
    "groq_api_key": "test-groq-key",  # and Groq entries (F02-T14)
}


def api_settings(url: str, domain: str = "zorzo", **overrides: object) -> ApiSettings:
    """Settings for an API under test, pointing at the given database; fakes unless overridden."""
    values: dict[str, object] = {
        "app_env": "local",
        "domain": domain,
        "database_url": url,
        "log_level": "INFO",
        "embedder": "fake",
        "reranker": "fake",
        "turnstile_secret": PASS_SECRET,
        "salt_seed": "test-seed-" * 4,
        "canary": TEST_CANARY,
        "guard_classifier": "fake",
        "models_file": ROOT / "tests/fixtures/models.test.yaml",
        "openrouter_api_key": "test-key",
        # Pinned: the settings read the environment, and a developer's LangSmith key must not turn tracing on.
        "langsmith_api_key": None,
        "langsmith_project": None,
        "langsmith_endpoint": None,
    }
    return ApiSettings(**{**values, **overrides})  # type: ignore[arg-type]


def short_reserve_limits(seconds: float) -> dict[str, object]:
    """The limits of a short `ANSWER_RESERVE`: the judge's timeout and the verification's reserve within
    it."""
    judge = seconds * JUDGE_SHARE_OF_RESERVE
    return {"answer_reserve": seconds, "timeout_judge": judge, "verify_reserve": judge}


# Most tests ask many questions from one client: limits high enough that they never apply. The gate tests
# pass their own, small ones.
ROOMY_LIMITS = {
    "rate_ip_burst": 10_000,
    "rate_ip_daily": 10_000,
    "rate_session_burst": 10_000,
    "rate_session_daily": 10_000,
}


def build_app(
    settings: ApiSettings,
    siteverify: FakeSiteverify | None = None,
    limits: dict[str, object] | None = None,
    openrouter: FakeOpenRouter | None = None,
) -> FastAPI:
    """The real app, with Turnstile's `siteverify` and OpenRouter replaced by stand-ins, alerts recorded
    on `app.state.alerter` and the given limits."""
    app = create_app(settings)
    gate = app.state.gate
    # Validated like the file, so a test never runs with values the app would refuse at startup.
    gate.limits = app.state.limits = Limits.model_validate(
        {**app.state.limits.model_dump(), **ROOMY_LIMITS, **(limits or {})}
    )
    gate.bot_check = TurnstileBotCheck(
        settings.turnstile_secret.get_secret_value(),
        gate.limits.timeout_turnstile,
        transport=(siteverify or FakeSiteverify()).transport(),
    )
    # The gateway again, wired as the app wires it, with the stand-in's transport and the test limits.
    old: ModelGateway = app.state.gateway
    discard_models(old)
    app.state.openrouter = fake = openrouter or FakeOpenRouter()
    app.state.alerter = RecordingAlerter()
    config = served(old.config, fake)
    app.state.gateway = build_gateway(
        config, {"openrouter": "test-key"}, app.state.db, app.state.alerter, gate.limits
    )
    # The tools again, with the test limits (their timeouts).
    state = app.state
    state.tools = wire_tools(
        settings.domain,
        state.domain,
        state.intents,
        state.vector_store,
        state.embedder,
        state.rerankers,
        gate.limits,
    )
    default_tool_step(fake)
    # The replaced gateway is never closed: its Router would keep its callbacks in LiteLLM's global lists, and
    # every later failure in the session would run them all (the cooldown tests then lose the race).
    cast(Any, old.models)._router.discard()
    return app


def discard_models(gateway: ModelGateway) -> None:
    """Release a replaced gateway's Router: its callbacks would otherwise pile up in LiteLLM's global lists
    and, with enough apps in one process, break the cooldown tests."""
    if isinstance(gateway.models, LiteLLMModels):
        gateway.models.discard()


def served(config: ModelsConfig, fake: FakeOpenRouter) -> ModelsConfig:
    """The models config with the OpenRouter provider pointing at the fake, served on a local port."""
    provider = config.providers["openrouter"].model_copy(update={"base_url": fake.serve()})
    return config.model_copy(update={"providers": {**config.providers, "openrouter": provider}})


def as_openai_kind(config: ModelsConfig) -> ModelsConfig:
    """The models config with the OpenRouter provider on the `openai` kind, Groq's and Google's path."""
    provider = config.providers["openrouter"].model_copy(update={"kind": "openai"})
    return config.model_copy(update={"providers": {**config.providers, "openrouter": provider}})


@pytest.fixture(autouse=True)
def _stop_fake_servers() -> Iterator[None]:
    yield
    stop_all()


def reset_tables(url: str, *tables: str) -> None:
    with psycopg.connect(url) as conn:
        for table in tables:
            conn.execute(f"DELETE FROM {table}")


Target = str | psycopg.Connection  # a database URL, or a connection a scene already holds open


@contextmanager
def connection(target: Target) -> Iterator[psycopg.Connection]:
    """`target` itself when it is an open connection (its owner commits), else a new connection to the
    database URL, committed on exit: a scene of several seeds holds one connection for all of them."""
    if isinstance(target, str):
        with psycopg.connect(target) as conn:
            yield conn
    else:
        yield target


def count_rows(target: Target, table: str) -> int:
    """The number of rows in `table`."""
    with connection(target) as conn:
        row = conn.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table))).fetchone()
    assert row is not None
    return int(row[0])


def seed_version(target: Target, status: str = "active", embed_model_tag: str = "fake") -> int:
    """A `corpus_versions` row; returns its version."""
    with connection(target) as conn:
        row = conn.execute(
            "INSERT INTO corpus_versions (status, embed_model_tag) VALUES (%s, %s) RETURNING version",
            (status, embed_model_tag),
        ).fetchone()
    assert row is not None
    return int(row[0])


def seed_eval_run(
    target: Target,
    version: int,
    metrics: Any,
    *,
    created_at: datetime | None = None,
    passed: bool = False,
    models: str = "c",
    run_kind: str = "pre_release",
    eval_set: str = "zorzo@abc",
    judge_model: str = "fake/judge",
    app_env: str = "local",
    fingerprints: Any = None,
) -> int:
    """An `eval_runs` row of `version` (the clock's now unless `created_at`); returns its id."""
    with connection(target) as conn:
        row = conn.execute(
            "INSERT INTO eval_runs (created_at, corpus_version, model_config_version, run_kind, dataset, "
            "metrics, passed, judge_model, app_env, fingerprints)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (
                created_at or datetime.now(UTC),
                version,
                models,
                run_kind,
                eval_set,
                Jsonb(metrics),
                passed,
                judge_model,
                app_env,
                None if fingerprints is None else Jsonb(fingerprints),
            ),
        ).fetchone()
    assert row is not None
    return int(row[0])


def seed_budget(url: str, cost: float, paid_disabled: bool = False, degraded: bool = False) -> None:
    """Today's (UTC) budget row with the given spend and states."""
    with psycopg.connect(url) as conn:
        conn.execute(
            "INSERT INTO budget_daily (day, cost_usd, paid_disabled_at, degraded_at) "
            "VALUES ((now() AT TIME ZONE 'UTC')::date, %s, CASE WHEN %s THEN now() END, "
            "CASE WHEN %s THEN now() END) ON CONFLICT (day) DO UPDATE SET cost_usd = EXCLUDED.cost_usd, "
            "paid_disabled_at = EXCLUDED.paid_disabled_at, degraded_at = EXCLUDED.degraded_at",
            (cost, paid_disabled, degraded),
        )


def bind_dashboard(url: str) -> None:
    """Points the in-process dashboard (Django) at the database `url`. Django reads its settings once per
    process, so the first call sets it up and later ones re-point its connection (F02-T01, page tests)."""
    import django
    from django.apps import apps
    from django.db import connections

    if not apps.ready:
        with pytest.MonkeyPatch.context() as env:  # the rest of the session keeps its own environment
            env.setenv("DJANGO_SETTINGS_MODULE", "rag_dashboard.settings")
            env.setenv("DATABASE_URL", url)
            env.setenv("APP_ENV", "local")
            from django.conf import settings

            # Read now, from the environment above; with no logging config, setup leaves the session's
            # logging (root level, handlers, pytest's capture) as it was.
            settings.LOGGING_CONFIG = None
            django.setup()
    connections.close_all()
    connections["default"].settings_dict["NAME"] = make_url(url).database


# A made-up key, never a real one, built in two parts. Fixed, with digits: gitleaks' generic rule skips a key
# with none, which a random one sometimes was.
MADE_UP_KEY = "sk-proj-" + "aB3dE5gH7jK9mN1pQ3sT5vW7yZ2bD4fH6jL8nP0r"


def gitleaks_fingerprints(folder: Path) -> str:
    """The fingerprints plain gitleaks gives the folder's findings, as a `.gitleaksignore` lists them."""
    report = subprocess.run(
        ["gitleaks", "dir", "--no-banner", "--redact", "--log-level", "error", "--exit-code", "0",
         "--report-format", "json", "--report-path", "-", str(folder)],
        capture_output=True, text=True, check=True,
    )  # fmt: skip
    return "".join(f"{item['Fingerprint']}\n" for item in json.loads(report.stdout))
