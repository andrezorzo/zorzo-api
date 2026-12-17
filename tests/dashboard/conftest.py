"""Shared by the dashboard tests: Django's test client and the text a reader sees (F02-T01), the repository's
limits and a runner for the dashboard's own processes."""

import os
import re
import subprocess
import sys
import time
import uuid
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from types import MappingProxyType
from typing import Any

import psycopg
import pytest
import yaml
from psycopg.types.json import Jsonb

from tests.conftest import bind_dashboard

PLAIN_STATIC_STORAGE = "django.contrib.staticfiles.storage.StaticFilesStorage"
ROOT = Path(__file__).resolve().parents[2]
LIMITS = yaml.safe_load((ROOT / "config/limits.yaml").read_text())
DASHBOARD_RUN_TIMEOUT_S = 60
SCRIPT = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.S | re.I)
SCRIPT_SRC = re.compile(r'\ssrc="/dash/static/([^"]+)"')
LIGHT = re.compile(r'<svg class="light"[^>]*>.*?</svg>', re.S)
# Tests that seed by day wait out the minutes around 00:00 UTC (`away_from_midnight`): `EDGE` (one minute) and
# a test's seeding-to-request time fit inside it.
MIDNIGHT_MARGIN = timedelta(minutes=2)
DAY = timedelta(days=1)
TRACE_LIFETIME = timedelta(days=31)  # a trace's `expires_at` past its creation (LLD "6.11 Retention")
TRACE_LATENCY_MS = 1000
TRACE_QUESTION = "Which AWS services has he used?"


def run_dashboard(
    args: list[str],
    url: str,
    cwd: Path = ROOT,
    env: Mapping[str, str | None] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Runs a dashboard process (a management command, the WSGI module) against the database `url`, with
    the shell's own variables and `env` over them; a None in `env` keeps the name from reaching it."""
    merged: dict[str, str | None] = {**os.environ, "DATABASE_URL": url, "APP_ENV": "local", **(env or {})}
    return subprocess.run(
        [sys.executable, *args],
        cwd=cwd,
        env={name: value for name, value in merged.items() if value is not None},
        capture_output=True,
        text=True,
        timeout=DASHBOARD_RUN_TIMEOUT_S,
    )


def write_limits(path: Path, **changes: object) -> Path:
    """The repository's limits with `changes` applied (None deletes the name), written to `path`."""
    merged = {**LIMITS, **changes}
    path.write_text(yaml.safe_dump({name: value for name, value in merged.items() if value is not None}))
    return path


def seed_snapshot(
    url: str, source: str, kind: str, payload: Mapping[str, Any], taken_at: datetime | None = None
) -> None:
    """One `external_snapshots` row, taken now unless `taken_at`."""
    with psycopg.connect(url) as conn:
        conn.execute(
            "INSERT INTO external_snapshots (taken_at, source, kind, payload) VALUES (%s, %s, %s, %s)",
            (taken_at or datetime.now(UTC), source, kind, Jsonb(payload)),
        )


def insert_public_trace(
    conn: psycopg.Connection,
    *,
    created_at: datetime | None = None,
    expires_at: datetime | None = None,
    outcome: str = "answered",
    intent: str | None = "about_andre",
    lang: str | None = "en",
    latency_ms: int | None = TRACE_LATENCY_MS,
    public_ok: bool = True,
    removed_at: datetime | None = None,
    session_hash: str | None = None,
    question: str = TRACE_QUESTION,
    claims: Sequence[Mapping[str, Any]] = (),
    cost_usd: Decimal = Decimal(0),
    payload: Mapping[str, Any] | None = None,
) -> uuid.UUID:
    """One `public_traces` row as the API writes it (created now and expiring in `TRACE_LIFETIME` unless said
    otherwise); returns its id. Its payload is built from `question`, `claims` and `outcome`, unless `payload`
    gives it whole. The caller commits."""
    now = datetime.now(UTC)
    if payload is None:
        payload = {
            "question": question,
            "events": [{"kind": "claim", **claim} for claim in claims],
            "cut": [],
            "done": {"cached": outcome == "cached", "contact": []},
        }
    row = conn.execute(
        "INSERT INTO public_traces (created_at, expires_at, outcome, intent, lang, latency_ms, public_ok, "
        "removed_at, session_hash, cost_usd, payload) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) "
        "RETURNING id",
        (
            created_at or now,
            expires_at or now + TRACE_LIFETIME,
            outcome,
            intent,
            lang,
            latency_ms,
            public_ok,
            removed_at,
            session_hash,
            cost_usd,
            Jsonb(payload),
        ),
    ).fetchone()
    assert row is not None
    return uuid.UUID(str(row[0]))


def seed_version_with_chunks(
    conn: psycopg.Connection,
    status: str,
    created_at: str = "now()",
    activated_at: str = "NULL",
    *,
    title: str = "Doc",
    doc_key: str = "doc",
    contents: Mapping[str, str] = MappingProxyType({"chunk": "text"}),
) -> tuple[int, dict[str, int]]:
    """A version (`created_at` and `activated_at` are SQL expressions) with one document, `title`, holding one
    chunk per `contents` entry (its hash to its content); returns the version and each chunk's id by hash. The
    caller commits."""
    row = conn.execute(
        "INSERT INTO corpus_versions (status, embed_model_tag, created_at, activated_at) "
        f"VALUES (%s, 'tag', {created_at}, {activated_at}) RETURNING version",
        (status,),
    ).fetchone()
    assert row
    version = int(row[0])
    document = conn.execute(
        "INSERT INTO documents (corpus_version, doc_key, title, kind, lang, authority, hash) "
        "VALUES (%s, %s, %s, 'faq', 'en', 1, 'h') RETURNING id",
        (version, doc_key, title),
    ).fetchone()
    assert document
    chunks = {}
    for chunk_hash, content in contents.items():
        chunk = conn.execute(
            "INSERT INTO chunks (document_id, corpus_version, heading_path, content, tokens, hash, "
            "embedding, tsv) VALUES (%s, %s, '', %s, 1, %s, array_fill(0.1, ARRAY[1024])::vector, "
            "''::tsvector) RETURNING id",
            (document[0], version, content, chunk_hash),
        ).fetchone()
        assert chunk
        chunks[chunk_hash] = int(chunk[0])
    return version, chunks


@pytest.fixture
def away_from_midnight() -> None:
    """Waits out the `MIDNIGHT_MARGIN` before and after 00:00 UTC, so a test that seeds by day and renders
    with the clock never straddles a day change. A frozen Python clock would split it from Postgres's `now()`,
    which the pages and the seeds also use."""
    now = datetime.now(UTC)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    since, until = now - midnight, midnight + DAY - now
    if since < MIDNIGHT_MARGIN:
        time.sleep((MIDNIGHT_MARGIN - since).total_seconds())
    elif until < MIDNIGHT_MARGIN:
        time.sleep((until + MIDNIGHT_MARGIN).total_seconds())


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


class Tables(HTMLParser):
    """Each table's rows under the `<h2>` before it (`<h2> / <h3>` under a group's `<h3>`): per row, the text
    of each cell; a screen-reader table's (`class="sr"`, a chart's figures) in `figures`, apart from the
    visible ones; and every link."""

    def __init__(self) -> None:
        super().__init__()
        self.tables: dict[str, list[list[str]]] = {}
        self.figures: dict[str, list[list[str]]] = {}
        self._sr = False
        self.links: list[str] = []
        self._heading: list[str] | None = None
        self._section = ""
        self._title = ""
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("h2", "h3"):
            self._heading = []
        elif tag == "table":
            self._sr = "sr" in (dict(attrs).get("class") or "").split()
        elif tag == "tr" and self._title:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []
        elif tag == "a":
            self.links.append(dict(attrs).get("href") or "")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("h2", "h3") and self._heading is not None:
            heading = " ".join(" ".join(self._heading).split())
            if tag == "h2":
                self._section = self._title = heading
            else:
                self._title = f"{self._section} / {heading}"
            self._heading = None
        elif tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(" ".join(" ".join(self._cell).split()))
            self._cell = None
        elif tag == "table":
            self._sr = False
        elif tag == "tr" and self._row is not None:
            (self.figures if self._sr else self.tables).setdefault(self._title, []).append(self._row)
            self._row = None

    def handle_data(self, data: str) -> None:
        if self._heading is not None:
            self._heading.append(data)
        if self._cell is not None:
            self._cell.append(data)


def parse_tables(html: str) -> Tables:
    parser = Tables()
    parser.feed(html)
    return parser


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


@contextmanager
def dashboard_client(url: str, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """Django's test client, bound to the database `url`, with production's DEBUG off (with it on, django-csp
    leaves the policy off 404 pages). The plain storage stands in for the manifest one, whose hashed names
    exist only after `collectstatic`."""
    bind_dashboard(url)
    from django.conf import settings
    from django.test import Client, override_settings

    storages = {**settings.STORAGES, "staticfiles": {"BACKEND": PLAIN_STATIC_STORAGE}}
    static_root = tmp_path_factory.mktemp("static")
    with override_settings(DEBUG=False, STORAGES=storages, STATIC_ROOT=static_root):
        yield Client()


def open_page(client: Any, path: str, url: str, lang: str | None = None) -> Any:
    """GETs `path` through the client, bound to the database `url` for the request, with `?lang=` if given."""
    bind_dashboard(url)
    return client.get(path, {"lang": lang} if lang is not None else {})


@pytest.fixture(scope="module")
def pages(corpus_database: str, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """The dashboard's test client, bound to the database the API under test writes."""
    with dashboard_client(corpus_database, tmp_path_factory) as client:
        yield client
