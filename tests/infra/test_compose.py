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
