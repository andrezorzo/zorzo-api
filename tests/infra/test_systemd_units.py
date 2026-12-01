"""The systemd units of the background jobs (LLD "7. Background processes"): the nightly retention job
(F01-T15 AC6) and the snapshot pull (F02-T03 AC4)."""

import configparser
import shlex
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UNITS = ROOT / "infra/systemd"
SNAPSHOT_INTERVAL_S = 15 * 60  # LLD "9. Values and configuration"
COMPOSE_FILE_CHECK = 'test -n "$$COMPOSE_FILE" && test -f "$$COMPOSE_FILE"'
SECONDS = {"s": 1, "min": 60, "h": 3600}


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
    # `-T`: no TTY under systemd, so compose never waits on or asks for one.
    assert command[1:6] == ["compose", "run", "--rm", "-T", "dashboard"]
    assert command[6:] == ["python", "apps/dashboard/manage.py", "retention"]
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


def seconds(span: str) -> int:
    """A systemd time span with one unit (`5min`, `90s`) in seconds."""
    number = span.rstrip("abcdefghijklmnopqrstuvwxyz")
    return int(number) * SECONDS[span[len(number) :]]


def test_the_snapshot_timer_runs_the_pull_every_snapshot_interval() -> None:
    service = parse(UNITS / "zorzo-snapshots.service")["Service"]
    timer = parse(UNITS / "zorzo-snapshots.timer")["Timer"]

    assert service["Type"] == "oneshot"
    command = shlex.split(service["ExecStart"])
    # `--no-deps`: a pull never starts the services the dashboard depends on (the migrations among them).
    assert command[1:7] == ["compose", "run", "--rm", "--no-deps", "-T", "dashboard"]
    assert command[7:] == ["python", "apps/dashboard/manage.py", "pull_snapshots"]
    assert seconds(service["TimeoutStartSec"]) < SNAPSHOT_INTERVAL_S
    assert timer["OnCalendar"] == "*-*-* *:00/15:00 UTC"  # SNAPSHOT_INTERVAL, on the quarter hour
    assert timer["Persistent"] == "true"
    assert timer["Unit"] == "zorzo-snapshots.service"


def test_the_snapshot_service_fails_without_a_compose_file() -> None:
    service = parse(UNITS / "zorzo-snapshots.service")["Service"]

    assert "COMPOSE_FILE" not in service.get("Environment", "")
    check = shlex.split(service["ExecStartPre"])
    assert check[:2] == ["/bin/sh", "-c"]
    assert check[2] == COMPOSE_FILE_CHECK
