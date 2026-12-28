"""The production compose file (F05-T03 AC1, supporting checks; plan "The production compose").

The proof that only SSH is reachable is the scan in the task's `provisioning.md`; these tests hold the file to
the rules that scan depends on: no published port but the admin's on loopback, the restart policies and start
order, each secret only in its own service and required, and APP_ENV=production in every app.
"""

import functools
import os
import re
import subprocess
from typing import Any

import pytest
import yaml

from tests.conftest import ROOT
from tests.infra.test_compose import COMPOSE, COMPOSE_TIMEOUT_S, _compose_available

PRODUCTION = ROOT / "infra/compose.production.yaml"
ENV_EXAMPLE = ROOT / "infra/.env.production.example"
LONG_RUNNING = ("postgres", "ollama", "api", "dashboard", "dashboard-admin", "cloudflared")
APPS = ("migrate", "api", "dashboard", "dashboard-admin", "ingest", "evals", "backup")
ADMIN_PORT = "127.0.0.1:8002:8002"
TUNNEL_TOKEN = "TUNNEL_TOKEN"
CLOUDFLARED_IMAGE = (
    "cloudflare/cloudflared:2026.11.2@sha256:55c7e3e8d89d5e8d20b75a82f3602cbf98e06db406e73e282073cfdc5a9a3af6"
)
# Each secret and the services that get it (written out from the plan and the apps' production checks).
SECRETS = {
    "POSTGRES_PASSWORD": {"postgres"},  # and every DATABASE_URL, checked apart
    "TURNSTILE_SECRET": {"api"},
    "SALT_SEED": {"api"},
    "CANARY": {"api"},
    "GROQ_API_KEY": {"api", "evals"},
    "OPENROUTER_API_KEY": {"api", "evals"},
    "GOOGLE_AI_API_KEY": {"api", "evals"},
    "TELEGRAM_BOT_TOKEN": {"api", "evals", "backup"},
    "TELEGRAM_CHAT_ID": {"api", "evals", "backup"},
    # Each R2 token only in the job that writes its bucket (F05-T04).
    "R2_DATA_WRITER_ACCESS_KEY_ID": {"ingest"},
    "R2_DATA_WRITER_SECRET_ACCESS_KEY": {"ingest"},
    "R2_BACKUP_WRITER_ACCESS_KEY_ID": {"backup"},
    "R2_BACKUP_WRITER_SECRET_ACCESS_KEY": {"backup"},
    "DJANGO_SECRET_KEY": {"migrate", "dashboard", "dashboard-admin"},
    TUNNEL_TOKEN: {"cloudflared"},
}
DATABASE_URL = (
    "postgresql://zorzo:${POSTGRES_PASSWORD:?set POSTGRES_PASSWORD in infra/.env}@postgres:5432/zorzo"
)
# The R2 values that aren't secrets, required by the jobs that use them (F05-T04).
R2_VALUES = {"R2_ENDPOINT": {"ingest", "backup"}, "DATA_BUCKET": {"ingest"}, "BACKUP_BUCKET": {"backup"}}
# Throwaway values for every required variable, so compose renders with no env file read.
REQUIRED_ENV = dict.fromkeys([*SECRETS, *R2_VALUES], "x")
EVAL_OOM_SCORE_ADJ = 500  # LLD section 9
OLLAMA_MEMORY_LIMIT = "3g"  # LLD section 9, OLLAMA_MEMORY_LIMIT
OLLAMA_MODEL_BOUNDS = {  # LLD section 9, "Environment variables": what OLLAMA_MEMORY_LIMIT is sized for
    "OLLAMA_CONTEXT_LENGTH": "4096",
    "OLLAMA_NUM_PARALLEL": "1",
    "OLLAMA_MAX_LOADED_MODELS": "1",
}
MEMORY_LIMITS = ("mem_limit", "memswap_limit", "mem_reservation")
ALL_PROFILES = [
    "--profile",
    "ingest",
    "--profile",
    "evals",
    "--profile",
    "backup",
    "--profile",
    "streamcheck",
]
VARIABLE = re.compile(r"\$\{([A-Z0-9_]+)")


@functools.cache
def services() -> dict[str, Any]:
    """The file's services, parsed once; read only."""
    return dict(yaml.safe_load(PRODUCTION.read_text())["services"])


def render(env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    """`docker compose config` of the file with only `env` (and PATH) in the environment and no env file."""
    return subprocess.run(
        ["docker", "compose", "-f", str(PRODUCTION), "--env-file", os.devnull, *ALL_PROFILES, "config", "-q"],
        env={"PATH": os.environ["PATH"], "HOME": os.environ.get("HOME", "/tmp"), **env},
        capture_output=True,
        text=True,
        timeout=COMPOSE_TIMEOUT_S,
        check=False,
    )


def test_no_port_is_published_but_the_admins_on_loopback() -> None:
    published = {name: service["ports"] for name, service in services().items() if "ports" in service}

    assert published == {"dashboard-admin": [ADMIN_PORT]}


def test_long_running_services_restart_and_migrate_runs_once() -> None:
    all_services = services()

    for name in LONG_RUNNING:
        assert all_services[name]["restart"] == "unless-stopped", name
    assert all_services["migrate"]["restart"] == "no"
    for name in ("ingest", "evals", "backup", "slow-stream"):  # under profiles, run by hand: never restarted
        assert "restart" not in all_services[name], name


def test_the_start_order() -> None:
    order = {name: service.get("depends_on", {}) for name, service in services().items()}
    healthy, completed, started = "service_healthy", "service_completed_successfully", "service_started"

    assert order["migrate"] == {"postgres": {"condition": healthy}}
    for name in ("dashboard", "dashboard-admin"):
        assert order[name] == {"migrate": {"condition": completed}}, name
    for name in ("api", "ingest", "evals"):
        assert order[name] == {"migrate": {"condition": completed}, "ollama": {"condition": started}}, name
    assert order["cloudflared"] == {"api": {"condition": started}, "dashboard": {"condition": started}}


def test_each_secret_reaches_only_its_services_and_is_required() -> None:
    for secret, owners in SECRETS.items():
        holders = set()
        for name, service in services().items():
            for key, value in service.get("environment", {}).items():
                if f"${{{secret}" in str(value) and key != "DATABASE_URL":
                    holders.add(name)
                    assert str(value).startswith(f"${{{secret}:?"), f"{name}.{key} must require {secret}"
        assert holders == owners, secret
    assert all("env_file" not in service for service in services().values())  # never every secret at once


def test_the_ingest_publishes_to_r2_and_the_backup_runs_the_backup_command() -> None:
    """F05-T04: production publishes only to the data bucket (LLD section 2, DataPublisher), and the backup
    job is the one-shot `backup` service the units run."""
    all_services = services()
    ingest, backup = all_services["ingest"], all_services["backup"]

    assert ingest["environment"]["DATA_PUBLISHER"] == "r2"
    assert backup["profiles"] == ["backup"]
    assert backup["build"]["target"] == "backup"
    assert backup["entrypoint"] == ["python", "-m", "rag_backup"]
    assert backup["image"] == "${IMAGE_REPO:-zorzo-api}/backup:${IMAGE_TAG:-local}"
    assert backup["depends_on"] == {"migrate": {"condition": "service_completed_successfully"}}
    for value, owners in R2_VALUES.items():
        holders = {name for name, service in all_services.items() if value in service.get("environment", {})}
        assert holders == owners, value
        for name in owners:
            written = all_services[name]["environment"][value]
            assert written.startswith(f"${{{value}:?"), f"{name}.{value} must be required"


def test_the_tunnel_token_reaches_only_cloudflared() -> None:
    all_services = services()
    cloudflared = all_services["cloudflared"]

    assert cloudflared["image"] == CLOUDFLARED_IMAGE
    assert cloudflared["command"] == ["tunnel", "--no-autoupdate", "run"]
    assert list(cloudflared["environment"]) == [TUNNEL_TOKEN]
    others = {name: service for name, service in all_services.items() if name != "cloudflared"}
    assert TUNNEL_TOKEN not in yaml.safe_dump(others)


def test_every_app_runs_in_production_with_the_production_models() -> None:
    all_services = services()

    for name in APPS:
        environment = all_services[name]["environment"]
        assert environment["APP_ENV"] == "production", name
        assert environment["DATABASE_URL"] == DATABASE_URL, name
        assert environment["MODELS_FILE"] == "config/models.yaml", name
        assert all_services[name]["image"].startswith("${IMAGE_REPO:-zorzo-api}/"), name
        assert all_services[name]["image"].endswith(":${IMAGE_TAG:-local}"), name
    assert all_services["api"]["environment"]["HOST"] == "0.0.0.0"
    assert all_services["dashboard"]["environment"]["DJANGO_ALLOWED_HOSTS"] == "backend.zorzo.dev.br"
    admin = all_services["dashboard-admin"]["environment"]
    assert admin["DJANGO_ALLOWED_HOSTS"] == "localhost,127.0.0.1"
    assert admin["DASH_ADMIN"] == "on"
    assert "DASH_ADMIN" not in all_services["dashboard"]["environment"]


def test_the_eval_run_is_the_process_the_kernel_kills_first() -> None:
    """F05-T30: when RAM and swap are both full, the OOM killer picks the run, never the API or Postgres."""
    all_services = services()

    assert all_services["evals"]["oom_score_adj"] == EVAL_OOM_SCORE_ADJ
    assert {name for name, service in all_services.items() if "oom_score_adj" in service} == {"evals"}


def test_only_ollama_has_a_memory_limit_and_it_allows_no_swap() -> None:
    """F05-T43: equal memory and swap limits give the container no swap, so the model's weights stay in RAM;
    any other service's limit would turn a peak (the API's, the eval run's) into an outage."""
    all_services = services()

    assert (
        all_services["ollama"]["mem_limit"] == all_services["ollama"]["memswap_limit"] == OLLAMA_MEMORY_LIMIT
    )
    for name, service in all_services.items():
        if name == "ollama":
            continue
        for key in MEMORY_LIMITS:
            assert key not in service, f"{name}.{key}"
        assert "memory" not in service.get("deploy", {}).get("resources", {}).get("limits", {}), name


def test_ollama_pins_the_context_slots_and_models_its_memory_limit_is_sized_for() -> None:
    """The 3g limit assumes one model, one slot and a 4096-token context; pinning keeps an image bump off."""
    environment = services()["ollama"]["environment"]

    assert {key: environment.get(key) for key in OLLAMA_MODEL_BOUNDS} == OLLAMA_MODEL_BOUNDS


def test_registry_images_are_the_local_stacks() -> None:
    local = yaml.safe_load(COMPOSE.read_text())["services"]

    for name in ("postgres", "ollama"):
        assert services()[name]["image"] == local[name]["image"], name


def test_the_slow_stream_stands_in_for_the_api_only_when_asked() -> None:
    slow = services()["slow-stream"]

    assert slow["profiles"] == ["streamcheck"]
    assert slow["pull_policy"] == "never"
    assert slow["networks"] == {"default": {"aliases": ["api"]}}


def test_the_env_example_names_every_variable_the_file_reads() -> None:
    read = set(VARIABLE.findall(PRODUCTION.read_text()))
    named = {
        line.lstrip("# ").partition("=")[0]
        for line in ENV_EXAMPLE.read_text().splitlines()
        if re.fullmatch(r"#? ?[A-Z0-9_]+=", line)
    }

    assert read == named
    assert all(
        not line.strip() or line.startswith("#") or line.endswith("=")
        for line in ENV_EXAMPLE.read_text().splitlines()
    )


@pytest.fixture(scope="module")
def compose() -> None:
    if not _compose_available():
        pytest.skip("needs the docker compose CLI")


def test_the_file_renders_with_every_required_variable(compose: None) -> None:
    rendered = render(REQUIRED_ENV)
    assert rendered.returncode == 0, rendered.stderr


def test_a_missing_secret_fails_the_render(compose: None) -> None:
    """One representative: the static test above holds every secret to `${NAME:?...}`."""
    rendered = render({k: v for k, v in REQUIRED_ENV.items() if k != TUNNEL_TOKEN})
    assert rendered.returncode != 0
    assert TUNNEL_TOKEN in rendered.stderr
