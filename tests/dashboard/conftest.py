"""Shared by the dashboard tests: Django's test client and the text a reader sees (F02-T01), the repository's
limits and a runner for the dashboard's own processes."""

import os
import re
import subprocess
import sys
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pytest
import yaml

from tests.conftest import bind_dashboard, create_migrated_database, drop_database

PLAIN_STATIC_STORAGE = "django.contrib.staticfiles.storage.StaticFilesStorage"
ROOT = Path(__file__).resolve().parents[2]
LIMITS = yaml.safe_load((ROOT / "config/limits.yaml").read_text())
DASHBOARD_RUN_TIMEOUT_S = 60
SCRIPT = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.S | re.I)
SCRIPT_SRC = re.compile(r'\ssrc="/dash/static/([^"]+)"')
LIGHT = re.compile(r'<svg class="light"[^>]*>.*?</svg>', re.S)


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
    """The text a reader sees: tags dropped, entities decoded, whitespace collapsed; a `<template>`'s content
    isn't rendered."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("head", "script", "style", "template"):
            self._skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in ("head", "script", "style", "template"):
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)


def visible_text(html: str) -> str:
    parser = _Text()
    parser.feed(html)
    return " ".join(" ".join(parser.parts).split())


def page_scripts(html: str) -> list[str]:
    """The static path of each script the page loads, each an external module under `/dash/static/` with no
    body: the CSP allows no inline script (LLD "Dashboard pages", "Reading without JavaScript")."""
    scripts = SCRIPT.findall(html)
    assert html.lower().count("<script") == len(scripts)
    paths = []
    for attributes, body in scripts:
        source = SCRIPT_SRC.search(attributes)
        assert 'type="module"' in attributes and source is not None and not body.strip(), attributes
        paths.append(source.group(1))
    return paths


def assert_no_inline_style(html: str) -> None:
    """No `style` attribute or `<style>` element: the CSP allows no inline style."""
    lowered = html.lower()
    assert " style=" not in lowered and "<style" not in lowered


def assert_the_light_is_decorative(html: str) -> None:
    """One light: an SVG hidden from assistive technology and from the focus order, holding no text."""
    lights = LIGHT.findall(html)
    assert len(lights) == 1
    opening = lights[0][: lights[0].index(">")]
    assert 'aria-hidden="true"' in opening and 'focusable="false"' in opening
    assert visible_text(html.replace(lights[0], "")) == visible_text(html)
    for tag in ("<text", "<title", "<desc", "<foreignobject"):
        assert tag not in lights[0].lower(), tag


@pytest.fixture
def db() -> Iterator[str]:
    """A fresh migrated database of the test's own, dropped after it."""
    url = create_migrated_database()
    yield url
    drop_database(url)


@contextmanager
def page_client(url: str, static_root: Path) -> Iterator[Any]:
    """Django's test client, bound to the database `url`, with production's DEBUG off (with it on, django-csp
    leaves the policy off 404 pages). The plain storage stands in for the manifest one, whose hashed names
    exist only after `collectstatic`."""
    bind_dashboard(url)
    from django.conf import settings
    from django.test import Client, override_settings

    storages = {**settings.STORAGES, "staticfiles": {"BACKEND": PLAIN_STATIC_STORAGE}}
    with override_settings(DEBUG=False, STORAGES=storages, STATIC_ROOT=static_root):
        yield Client()


@pytest.fixture(scope="module")
def pages(corpus_database: str, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """The page client bound to the database the API under test writes."""
    with page_client(corpus_database, tmp_path_factory.mktemp("static")) as client:
        yield client
