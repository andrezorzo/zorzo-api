"""Shared by the dashboard tests: Django's test client and the text a reader sees (F02-T01), the repository's
limits and a runner for the dashboard's own processes."""

import os
import subprocess
import sys
from collections.abc import Iterator, Mapping
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pytest
import yaml

from tests.conftest import bind_dashboard

PLAIN_STATIC_STORAGE = "django.contrib.staticfiles.storage.StaticFilesStorage"
ROOT = Path(__file__).resolve().parents[2]
LIMITS = yaml.safe_load((ROOT / "config/limits.yaml").read_text())
DASHBOARD_RUN_TIMEOUT_S = 60


def run_dashboard(
    args: list[str], url: str, cwd: Path = ROOT, env: Mapping[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Runs a dashboard process (a management command, the WSGI module) against the database `url`."""
    return subprocess.run(
        [sys.executable, *args],
        cwd=cwd,
        env={**os.environ, "DATABASE_URL": url, "APP_ENV": "local", **(env or {})},
        capture_output=True,
        text=True,
        timeout=DASHBOARD_RUN_TIMEOUT_S,
    )


def write_limits(path: Path, **changes: object) -> Path:
    """The repository's limits with `changes` applied (None deletes the name), written to `path`."""
    merged = {**LIMITS, **changes}
    path.write_text(yaml.safe_dump({name: value for name, value in merged.items() if value is not None}))
    return path


class _Text(HTMLParser):
    """The text a reader sees: tags dropped, entities decoded, whitespace collapsed."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("head", "script", "style"):
            self._skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in ("head", "script", "style"):
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)


def visible_text(html: str) -> str:
    parser = _Text()
    parser.feed(html)
    return " ".join(" ".join(parser.parts).split())


@pytest.fixture(scope="module")
def pages(corpus_database: str, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """Django's test client, bound to the database the API under test writes, with production's DEBUG off
    (with it on, django-csp leaves the policy off 404 pages). The plain storage stands in for the manifest
    one, whose hashed names exist only after `collectstatic`."""
    bind_dashboard(corpus_database)
    from django.conf import settings
    from django.test import Client, override_settings

    storages = {**settings.STORAGES, "staticfiles": {"BACKEND": PLAIN_STATIC_STORAGE}}
    static_root = tmp_path_factory.mktemp("static")
    with override_settings(DEBUG=False, STORAGES=storages, STATIC_ROOT=static_root):
        yield Client()
