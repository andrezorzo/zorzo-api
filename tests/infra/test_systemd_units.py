"""F01-T15 AC6: the systemd units that run the retention job nightly (LLD "7. Background processes")."""

import configparser
import shlex
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UNITS = ROOT / "infra/systemd"


def parse(path: Path) -> configparser.ConfigParser:
    unit = configparser.ConfigParser(interpolation=None, strict=False)
    unit.optionxform = str  # type: ignore[assignment,method-assign]  # systemd keys are case-sensitive
    unit.read_string(path.read_text())
    return unit


def test_the_retention_timer_runs_the_command_nightly() -> None:
    service = parse(UNITS / "zorzo-retention.service")
    timer = parse(UNITS / "zorzo-retention.timer")

    assert service["Service"]["Type"] == "oneshot"
    command = shlex.split(service["Service"]["ExecStart"])
    # `--no-deps`: the job starts no other service (the `dashboard` service depends on `migrate`, F02-T01);
    # `-T`: no TTY under systemd, so compose never waits on or asks for one.
    assert command[1:7] == ["compose", "run", "--rm", "--no-deps", "-T", "dashboard"]
    assert command[7:] == ["python", "apps/dashboard/manage.py", "retention"]
    assert timer["Timer"]["OnCalendar"] == "*-*-* 03:30:00 UTC"  # RETENTION_SCHEDULE (LLD 9)
    assert timer["Timer"]["Persistent"] == "true"
    assert timer["Timer"]["Unit"] == "zorzo-retention.service"


def test_the_retention_service_fails_without_a_compose_file() -> None:
    """No default: without a drop-in naming the production compose file, the unit would otherwise start the
    local one, find an empty database and exit 0 having deleted nothing."""
    service = parse(UNITS / "zorzo-retention.service")["Service"]

    assert "COMPOSE_FILE" not in service.get("Environment", "")
    check = shlex.split(service["ExecStartPre"])
    assert check[:2] == ["/bin/sh", "-c"]
    assert check[2] == 'test -n "$$COMPOSE_FILE" && test -f "$$COMPOSE_FILE"'
