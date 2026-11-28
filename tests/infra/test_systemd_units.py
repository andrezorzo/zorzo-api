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
    assert command[1:5] == ["compose", "run", "--rm", "dashboard"]
    assert command[5:] == ["python", "apps/dashboard/manage.py", "retention"]
    assert timer["Timer"]["OnCalendar"] == "*-*-* 03:30:00 UTC"  # RETENTION_SCHEDULE (LLD 9)
    assert timer["Timer"]["Persistent"] == "true"
    assert timer["Timer"]["Unit"] == "zorzo-retention.service"
