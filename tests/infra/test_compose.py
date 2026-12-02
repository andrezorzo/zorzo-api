"""F02-T03 AC4: the UptimeRobot key reaches the dashboard only from the env file (LLD "9. Values and
configuration")."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "infra/compose.yaml"
ENV_EXAMPLE = ROOT / "infra/.env.example"
KEY = "UPTIMEROBOT_API_KEY"


def test_the_uptimerobot_key_reaches_the_dashboard_only_from_the_env_file() -> None:
    services = yaml.safe_load(COMPOSE.read_text())["services"]

    assert services["dashboard"]["environment"][KEY] == "${UPTIMEROBOT_API_KEY:-}"
    assert services["dashboard"]["environment"]["UPTIMEROBOT_MONITOR_ID"] == "${UPTIMEROBOT_MONITOR_ID:-}"
    # Named in the example without a value, commented out like the other optional keys.
    lines = ENV_EXAMPLE.read_text().splitlines()
    assert [line for line in lines if KEY in line] == [f"# {KEY}="]


MODELS_SERVICES = ("api", "dashboard", "ingest")
LOCAL_MODELS = "config/models.local.yaml"
# The variables compose requires to render the file, set to throwaway values (no env file is read).
REQUIRED_ENV = {"POSTGRES_PASSWORD": "x", "SALT_SEED": "x", "CANARY": "x"}


def test_api_dashboard_and_ingest_read_one_models_file() -> None:
    """F02-T07: the dashboard's chain check and ingest's gated activation compare the file the API runs."""
    services = yaml.safe_load(COMPOSE.read_text())["services"]

    assert {services[name]["environment"]["MODELS_FILE"] for name in MODELS_SERVICES} == {LOCAL_MODELS}


@pytest.mark.skipif(shutil.which("docker") is None, reason="needs the docker compose CLI")
def test_the_models_file_never_comes_from_the_shell() -> None:
    """A MODELS_FILE exported on the host (a host path) never reaches the containers."""
    rendered = subprocess.run(
        [
            "docker",
            "compose",
            "-f",
            str(COMPOSE),
            "--env-file",
            os.devnull,
            "--profile",
            "ingest",
            "config",
            "--format",
            "json",
        ],
        env={**os.environ, **REQUIRED_ENV, "MODELS_FILE": "/home/someone/models.yaml"},
        capture_output=True,
        text=True,
        check=True,
    )
    services = json.loads(rendered.stdout)["services"]
    assert {services[name]["environment"]["MODELS_FILE"] for name in MODELS_SERVICES} == {LOCAL_MODELS}
