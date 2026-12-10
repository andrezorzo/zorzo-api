"""The local stack's compose file (LLD "9. Values and configuration").

F02-T03 AC4: the UptimeRobot key reaches the dashboard only from the env file. F02-T07: the api, the dashboard
and ingest read one models file, set from the env file. F02-T10: the owner's admin is its own service, bound
to localhost. F03-T05 AC3: the one-shot `evals` service runs the eval command with the api's image and
models file, and its keys only from the env file.
"""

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
PROFILES = ["--profile", "ingest", "--profile", "evals"]  # the one-shot services
RENDER = ["docker", "compose", "-f", str(COMPOSE), "--env-file", os.devnull, *PROFILES, "config"]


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


@pytest.mark.skipif(not _compose_available(), reason="needs the docker compose CLI")
def test_a_models_file_set_for_compose_reaches_all_three() -> None:
    rendered = subprocess.run(
        [*RENDER, "--format", "json"],
        env={**os.environ, **REQUIRED_ENV, "MODELS_FILE": OTHER_MODELS},
        capture_output=True,
        text=True,
        timeout=COMPOSE_TIMEOUT_S,
        check=True,
    )
    services = json.loads(rendered.stdout)["services"]
    assert {services[name]["environment"]["MODELS_FILE"] for name in MODELS_SERVICES} == {OTHER_MODELS}
