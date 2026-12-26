"""The local stack's compose file (LLD "9. Values and configuration").

F02-T03 AC4: the UptimeRobot key reaches the dashboard only from the env file. F02-T07: the api, the dashboard
and ingest read one models file, set from the env file. F02-T10: the owner's admin is its own service, bound
to localhost. F03-T05 AC3: the one-shot `evals` service runs the eval command with the api's image and
models file, and its keys only from the env file. F05-T04: the one-shot `backup` service runs the backup
command with the backup writer's token only.
"""

import functools
import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "infra/compose.yaml"
ENV_EXAMPLE = ROOT / "infra/.env.example"
KEY = "UPTIMEROBOT_API_KEY"
MODELS_SERVICES = ("api", "dashboard", "ingest", "evals")
# Every key the eval command may read, each optional and only from the env file (written out from the plan).
EVALS_SECRETS = (
    "OPENROUTER_API_KEY",
    "GOOGLE_AI_API_KEY",
    "GROQ_API_KEY",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID",
)
OTHER_MODELS = "config/models.other.yaml"  # any path: compose only passes it on
LOCAL_MODELS = "config/models.local.yaml"  # the default: the local config, no paid provider
# The variables compose requires to render the file, set to throwaway values (no env file is read).
REQUIRED_ENV = {"POSTGRES_PASSWORD": "x", "SALT_SEED": "x", "CANARY": "x"}
COMPOSE_TIMEOUT_S = 30
PROFILES = ["--profile", "ingest", "--profile", "evals", "--profile", "backup"]  # the one-shot services
# What the backup command reads from the env file, each optional locally (F05-T04).
BACKUP_VARIABLES = (
    "R2_ENDPOINT",
    "BACKUP_BUCKET",
    "R2_BACKUP_WRITER_ACCESS_KEY_ID",
    "R2_BACKUP_WRITER_SECRET_ACCESS_KEY",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID",
)
DATA_WRITER = ("R2_DATA_WRITER_ACCESS_KEY_ID", "R2_DATA_WRITER_SECRET_ACCESS_KEY")
RENDER = ["docker", "compose", "-f", str(COMPOSE), "--env-file", os.devnull, *PROFILES, "config"]


@functools.cache
def _compose_available() -> bool:
    try:
        version = subprocess.run(
            ["docker", "compose", "version"], capture_output=True, timeout=COMPOSE_TIMEOUT_S, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return version.returncode == 0


def test_the_uptimerobot_key_reaches_the_dashboard_only_from_the_env_file() -> None:
    services = yaml.safe_load(COMPOSE.read_text())["services"]

    assert services["dashboard"]["environment"][KEY] == "${UPTIMEROBOT_API_KEY:-}"
    assert services["dashboard"]["environment"]["UPTIMEROBOT_MONITOR_ID"] == "${UPTIMEROBOT_MONITOR_ID:-}"
    # Named in the example without a value, commented out like the other optional keys.
    lines = ENV_EXAMPLE.read_text().splitlines()
    assert [line for line in lines if KEY in line] == [f"# {KEY}="]


def test_the_admin_is_its_own_service_bound_to_localhost() -> None:
    services = yaml.safe_load(COMPOSE.read_text())["services"]
    admin = services["dashboard-admin"]

    assert admin["environment"]["DASH_ADMIN"] == "on"
    assert admin["ports"] == ["127.0.0.1:8002:8002"]
    assert "--bind" in admin["command"] and "0.0.0.0:8002" in admin["command"]  # inside the container
    assert "DASH_ADMIN" not in services["dashboard"]["environment"]


def test_the_evals_service_reads_the_apis_models_file_and_its_keys_from_the_env_file() -> None:
    services = yaml.safe_load(COMPOSE.read_text())["services"]
    evals, api = services["evals"], services["api"]

    assert evals["profiles"] == ["evals"]  # one-shot: never started by `up`
    assert evals["build"] == api["build"]  # the api image: the reranker and the classifier baked in, offline
    assert evals["entrypoint"] == ["python", "-m", "rag_evals"]  # `run evals --nightly` appends the arguments
    environment = evals["environment"]
    assert environment["MODELS_FILE"] == api["environment"]["MODELS_FILE"]
    for name in EVALS_SECRETS:
        assert environment[name] == f"${{{name}:-}}", name
    assert environment["GUARD_CLASSIFIER"] == "prompt_guard"
    assert set(evals["depends_on"]) == {"migrate", "ollama"}
    lines = ENV_EXAMPLE.read_text().splitlines()
    assert "# GROQ_API_KEY=" in lines  # named in the example, commented out like the other optional keys


def test_the_ingest_service_appends_its_arguments_to_the_ingest_command() -> None:
    """`run --rm ingest --activate` must add `--activate`, not replace the command (F03-T05 review)."""
    ingest = yaml.safe_load(COMPOSE.read_text())["services"]["ingest"]

    assert ingest["entrypoint"] == ["python", "-m", "rag_ingest"]
    assert "command" not in ingest  # a bare `run --rm ingest` runs the ingest with no arguments, as before


def test_api_dashboard_and_ingest_use_one_models_file_value() -> None:
    """The dashboard's chain check and ingest's gated activation compare the file the API runs."""
    services = yaml.safe_load(COMPOSE.read_text())["services"]

    values = {services[name]["environment"]["MODELS_FILE"] for name in MODELS_SERVICES}
    assert values == {f"${{MODELS_FILE:-{LOCAL_MODELS}}}"}  # unset, the local config: no paid call by default
    lines = ENV_EXAMPLE.read_text().splitlines()
    assert "# MODELS_FILE=" in lines  # named in the example, commented out like the other optional values


def test_the_backup_service_runs_the_backup_command_with_only_the_backup_token() -> None:
    services = yaml.safe_load(COMPOSE.read_text())["services"]
    backup = services["backup"]

    assert backup["profiles"] == ["backup"]  # one-shot: never started by `up`
    assert backup["build"]["target"] == "backup"  # the base image plus postgresql-client-17
    assert backup["entrypoint"] == ["python", "-m", "rag_backup"]  # `run backup dump` appends the command
    environment = backup["environment"]
    assert environment["APP_ENV"] == "local"
    for name in BACKUP_VARIABLES:
        assert environment[name] == f"${{{name}:-}}", name
    assert not set(DATA_WRITER) & set(environment)  # the data writer's token stays with the ingest
    assert set(backup["depends_on"]) == {"migrate"}
    lines = ENV_EXAMPLE.read_text().splitlines()
    for name in BACKUP_VARIABLES[:4]:
        assert f"# {name}=" in lines, name  # named in the example, commented out like the other optional keys


@pytest.fixture
def compose() -> None:
    """Skips a test when the docker compose CLI isn't there (checked once, on first use)."""
    if not _compose_available():
        pytest.skip("needs the docker compose CLI")


def rendered_models_files(models_file: str | None) -> set[str]:
    """The `MODELS_FILE` each models service gets once compose renders the file, with `models_file` set in
    its environment (unset when None; the caller's own value never leaks in)."""
    env = {k: v for k, v in os.environ.items() if k != "MODELS_FILE"}
    if models_file is not None:
        env["MODELS_FILE"] = models_file
    rendered = subprocess.run(
        [*RENDER, "--format", "json"],
        env={**env, **REQUIRED_ENV},
        capture_output=True,
        text=True,
        timeout=COMPOSE_TIMEOUT_S,
        check=False,
    )
    assert rendered.returncode == 0, rendered.stderr
    services = json.loads(rendered.stdout)["services"]
    return {services[name]["environment"]["MODELS_FILE"] for name in MODELS_SERVICES}


def test_a_models_file_set_for_compose_reaches_every_models_service(compose: None) -> None:
    assert rendered_models_files(OTHER_MODELS) == {OTHER_MODELS}


def test_with_no_models_file_set_every_models_service_gets_the_local_config(compose: None) -> None:
    assert rendered_models_files(None) == {LOCAL_MODELS}


@pytest.mark.parametrize("compose_file", ["compose.yaml", "compose.production.yaml"])
def test_every_backup_run_builds_the_backup_image_from_the_checkout(compose_file: str) -> None:
    # The `backup` profile keeps the service out of a plain `docker compose build` (infra/provision.sh):
    # without `pull_policy: build`, the image built once would run forever, whatever the checkout became. With
    # it, each `docker compose run backup` (the units) builds it first, from the build cache when nothing
    # changed.
    backup = yaml.safe_load((COMPOSE.parent / compose_file).read_text())["services"]["backup"]

    assert backup["profiles"] == ["backup"]
    assert backup["pull_policy"] == "build"
