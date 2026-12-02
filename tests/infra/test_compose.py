"""F02-T03 AC4: the UptimeRobot key reaches the dashboard only from the env file (LLD "9. Values and
configuration")."""

from pathlib import Path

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


def test_the_dashboard_reads_the_models_file_the_api_runs_with() -> None:
    """F02-T07: the active chain shows only when both services read the same models file."""
    services = yaml.safe_load(COMPOSE.read_text())["services"]

    api, dashboard = services["api"]["environment"], services["dashboard"]["environment"]
    assert dashboard.get("MODELS_FILE") == api["MODELS_FILE"] == "${MODELS_FILE:-config/models.local.yaml}"
