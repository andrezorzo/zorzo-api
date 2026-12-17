"""F02-T09: the public sources page `/dash/sources` (spec, seam 1).

Each database is its own: a copy of the session's fixture corpus ingest (`create_corpus_database()`), or
one made by `create_migrated_database()` and filled by the real ingest command with the fake embedder;
activating a version would break the session's shared `corpus_database`. The page is read over HTTP through
the dashboard, in-process with Django's test client, as on the trace page.
"""

import re
import shutil
from collections.abc import Iterator
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import psycopg
import pytest

from tests.conftest import (
    ROOT,
    create_corpus_database,
    create_migrated_database,
    drop_database,
    ingest_candidate,
    run_ingest,
)
from tests.dashboard.conftest import (
    assert_no_inline_style,
    assert_the_light_is_decorative,
    dashboard_client,
    open_page,
    page_scripts,
    visible_text,
)

FIXTURE_CORPUS = ROOT / "tests/fixtures/corpus"
REMOVED_FILE, REMOVED_KEY = "site-en.md", "site-design"  # the fixture document the second ingest leaves out
TEST_CACHE_TTL_S = 41  # not the default, so the header can only come from the setting
NO_DATE = "—"
SITE = "https://zorzo.dev.br/"
# The fixture corpus as stored: doc_key, title, kind, language, `updated` ("—" without one), `source_url`.
FIXTURE_SOURCES = [
    ("faq-en", "FAQ", "faq", "en", "2026-11-20", "https://zorzo.dev.br/dash/sources#faq-en"),
    ("narrativa-pt", "Narrativa de carreira", "narrative", "pt", NO_DATE, None),
    (
        "site-design",
        "How this site works",
        "site_doc",
        "en",
        NO_DATE,
        "https://github.com/andrezorzo/zorzo-api",
    ),
]
SECTION_LINKS = {
    "faq-en": f"{SITE}?lang=en#faq",
    "faq-pt": f"{SITE}?lang=pt#faq",
    "narrative-en": f"{SITE}?lang=en#narrative",
    "narrative-pt": f"{SITE}?lang=pt#narrative",
}
# How the page links each document of the domain corpus: a page of the site by its path (F05-T10).
DOMAIN_LINKS = {
    "dashboard-defenses-en": "/blog/dashboard-defenses/",
    "dashboard-defenses-pt": "/pt/blog/dashboard-defenses/",
    "dashboard-overview-activity-en": "/blog/dashboard-overview-activity/",
    "dashboard-overview-activity-pt": "/pt/blog/dashboard-overview-activity/",
    "dashboard-overview-status-en": "/blog/dashboard-overview-status/",
    "dashboard-overview-status-pt": "/pt/blog/dashboard-overview-status/",
    "dashboard-trace-and-sources-en": "/blog/dashboard-trace-and-sources/",
    "dashboard-trace-and-sources-pt": "/pt/blog/dashboard-trace-and-sources/",
    "evals-layers-and-metrics-en": "/blog/evals-layers-and-metrics/",
    "evals-layers-and-metrics-pt": "/pt/blog/evals-layers-and-metrics/",
    "evals-model-rounds-en": "/blog/evals-model-rounds/",
    "evals-model-rounds-pt": "/pt/blog/evals-model-rounds/",
    "evals-pre-release-and-nightly-runs-en": "/blog/evals-pre-release-and-nightly-runs/",
    "evals-pre-release-and-nightly-runs-pt": "/pt/blog/evals-pre-release-and-nightly-runs/",
    "evals-reading-the-evals-page-en": "/blog/evals-reading-the-evals-page/",
    "evals-reading-the-evals-page-pt": "/pt/blog/evals-reading-the-evals-page/",
    "evals-the-activation-gate-en": "/blog/evals-the-activation-gate/",
    "evals-the-activation-gate-pt": "/pt/blog/evals-the-activation-gate/",
    "evals-the-eval-judge-en": "/blog/evals-the-eval-judge/",
    "evals-the-eval-judge-pt": "/pt/blog/evals-the-eval-judge/",
    "evals-the-eval-set-en": "/blog/evals-the-eval-set/",
    "evals-the-eval-set-pt": "/pt/blog/evals-the-eval-set/",
    "faq-en": "/?lang=en#faq",
    "faq-pt": "/?lang=pt#faq",
    "how-the-site-works-en": "/blog/how-the-site-works/",
    "how-the-site-works-pt": "/pt/blog/how-the-site-works/",
    "how-this-was-built-code-to-merge-en": "/blog/how-this-was-built-code-to-merge/",
    "how-this-was-built-code-to-merge-pt": "/pt/blog/how-this-was-built-code-to-merge/",
    "how-this-was-built-idea-to-spec-en": "/blog/how-this-was-built-idea-to-spec/",
    "how-this-was-built-idea-to-spec-pt": "/pt/blog/how-this-was-built-idea-to-spec/",
    "how-this-was-built-tasks-and-plans-en": "/blog/how-this-was-built-tasks-and-plans/",
    "how-this-was-built-tasks-and-plans-pt": "/pt/blog/how-this-was-built-tasks-and-plans/",
    "narrative-en": "/?lang=en#narrative",
    "narrative-pt": "/?lang=pt#narrative",
    "project-botb-en": "https://github.com/battle-of-the-bits",
    "project-botb-pt": "https://github.com/battle-of-the-bits",
    "project-prosa-en": "https://github.com/andrezorzo/prosa",
    "project-prosa-pt": "https://github.com/andrezorzo/prosa",
    "reading-the-dashboard-en": "/blog/reading-the-dashboard/",
    "reading-the-dashboard-pt": "/pt/blog/reading-the-dashboard/",
    "resume-en": "/andre-zorzo-resume.pdf",
    "resume-pt": "/andre-zorzo-resume.pdf",
    "understanding-the-code-backend-en": "/blog/understanding-the-code-backend/",
    "understanding-the-code-backend-pt": "/pt/blog/understanding-the-code-backend/",
    "understanding-the-code-request-en": "/blog/understanding-the-code-request/",
    "understanding-the-code-request-pt": "/pt/blog/understanding-the-code-request/",
    "understanding-the-code-site-en": "/blog/understanding-the-code-site/",
    "understanding-the-code-site-pt": "/pt/blog/understanding-the-code-site/",
}


class _Rows(HTMLParser):
    """The table rows that are link targets: each row's id, its first link (or None) and its text."""

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[dict[str, Any]] = []
        self._row: dict[str, Any] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        found = dict(attrs)
        if tag == "tr" and found.get("id"):
            self._row = {"id": found["id"], "href": None, "text": []}
            self.rows.append(self._row)
        elif tag == "a" and self._row is not None and self._row["href"] is None:
            self._row["href"] = found.get("href")

    def handle_endtag(self, tag: str) -> None:
        if tag == "tr" and self._row is not None:
            self._row["text"] = " ".join(" ".join(self._row["text"]).split())
            self._row = None

    def handle_data(self, data: str) -> None:
        if self._row is not None:
            self._row["text"].append(data)


def source_rows(html: str) -> list[dict[str, Any]]:
    parser = _Rows()
    parser.feed(html)
    return parser.rows


@pytest.fixture(scope="module")
def fixture_database() -> Iterator[str]:
    """The fixture corpus ingested and active, read only by the tests that use it."""
    url = create_corpus_database()
    yield url
    drop_database(url)


@pytest.fixture
def fresh_database() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


@pytest.fixture
def corpus_copy() -> Iterator[str]:
    """The fixture corpus ingested and active, in a database of the test's own, which it may change."""
    url = create_corpus_database()
    yield url
    drop_database(url)


@pytest.fixture(scope="module")
def client(fixture_database: str, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """The dashboard's test client; each request binds it to the database it reads (`open_sources`)."""
    with dashboard_client(fixture_database, tmp_path_factory) as client:
        yield client


def open_sources(client: Any, url: str, lang: str | None = None) -> Any:
    return open_page(client, "/dash/sources", url, lang)


def active_version(url: str) -> int:
    with psycopg.connect(url) as conn:
        row = conn.execute("SELECT version FROM corpus_versions WHERE status = 'active'").fetchone()
    assert row is not None
    return int(row[0])


# -- AC1: the active version's sources --------------------------------------------------------------------


def test_the_page_lists_the_active_versions_sources(client: Any, fixture_database: str) -> None:
    response = open_sources(client, fixture_database)

    assert response.status_code == 200
    assert response["Content-Type"] == "text/html; charset=utf-8"
    html = response.content.decode()
    text = visible_text(html)
    version = active_version(fixture_database)
    assert f"{len(FIXTURE_SOURCES)} sources · corpus version {version}" in text
    rows = source_rows(html)
    assert [row["id"] for row in rows] == [key for key, *_ in FIXTURE_SOURCES]  # ordered by doc_key
    for row, (_, title, kind, lang, updated, _) in zip(rows, FIXTURE_SOURCES, strict=True):
        assert row["text"] == f"{title} {kind} {lang} {updated}"


def test_a_removed_source_disappears_once_its_version_is_active(
    client: Any, corpus_copy: str, tmp_path: Path
) -> None:
    before = open_sources(client, corpus_copy).content.decode()
    smaller = tmp_path / "corpus"
    shutil.copytree(FIXTURE_CORPUS, smaller)
    (smaller / REMOVED_FILE).unlink()

    candidate = ingest_candidate(corpus_copy, tmp_path / "data", smaller)

    while_candidate = open_sources(client, corpus_copy).content.decode()
    assert while_candidate == before  # a candidate is not what the agent answers from
    activated = run_ingest(corpus_copy, tmp_path / "data", "--activate-version", str(candidate))
    assert activated.returncode == 0, activated.stdout + activated.stderr
    html = open_sources(client, corpus_copy).content.decode()
    assert [row["id"] for row in source_rows(html)] == [
        key for key, *_ in FIXTURE_SOURCES if key != REMOVED_KEY
    ]
    assert f"{len(FIXTURE_SOURCES) - 1} sources · corpus version {candidate}" in visible_text(html)


def test_no_active_version_shows_no_sources(client: Any, fresh_database: str) -> None:
    response = open_sources(client, fresh_database)

    assert response.status_code == 200
    html = response.content.decode()
    assert source_rows(html) == []
    assert "The agent has no sources right now." in visible_text(html)


def test_the_sources_page_keeps_the_rules_of_every_page(client: Any, corpus_copy: str) -> None:
    from django.test import override_settings

    with psycopg.connect(corpus_copy) as conn:
        conn.execute("UPDATE documents SET title = 'How <b>x</b> works' WHERE doc_key = %s", (REMOVED_KEY,))
    empty = create_migrated_database()
    try:
        with override_settings(DASH_CACHE_TTL=TEST_CACHE_TTL_S):
            responses = {"sources": open_sources(client, corpus_copy), "none": open_sources(client, empty)}
    finally:
        drop_database(empty)

    for state, response in responses.items():
        assert response.status_code == 200, state
        assert response["Cache-Control"] == f"public, max-age={TEST_CACHE_TTL_S}", state
        assert response["X-Content-Type-Options"] == "nosniff"
        assert response["X-Frame-Options"] == "DENY"
        assert response["Referrer-Policy"] == "same-origin"
        policy = dict(
            (d.split()[0], d.split()[1:]) for d in response["Content-Security-Policy"].split(";") if d.strip()
        )
        for directive in ("default-src", "script-src", "style-src", "font-src", "img-src"):
            assert policy[directive] == ["'self'"], (state, directive)
        html = response.content.decode().lower()
        assert page_scripts(html) == ["pages/js/light.js"]  # F02-T11: the light, on every public page
        assert_the_light_is_decorative(response.content.decode())
        assert_no_inline_style(html)
    html = responses["sources"].content.decode()
    assert "How &lt;b&gt;x&lt;/b&gt; works" in html
    assert "<b>x</b>" not in html
    assert "How <b>x</b> works" in visible_text(html)  # shown as text


# -- AC2: links by source_url -----------------------------------------------------------------------------


@pytest.fixture(scope="module")
def domain_database(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    """The domain's real corpus, ingested by the real command (fake embedder) and active."""
    url = create_migrated_database()
    result = run_ingest(url, tmp_path_factory.mktemp("data"), "--activate")
    assert result.returncode == 0, result.stdout + result.stderr
    yield url
    drop_database(url)


def test_the_faq_and_the_narrative_link_to_their_sections_on_the_site(
    client: Any, domain_database: str
) -> None:
    with psycopg.connect(domain_database) as conn:
        stored: dict[str, str] = dict(
            conn.execute(
                "SELECT doc_key, source_url FROM documents d JOIN corpus_versions v "
                "ON v.version = d.corpus_version WHERE v.status = 'active'"
            ).fetchall()
        )
    assert {key: stored[key] for key in SECTION_LINKS} == SECTION_LINKS

    rows = {row["id"]: row for row in source_rows(open_sources(client, domain_database).content.decode())}

    assert set(rows) == set(stored)  # each row is the target of `#<doc_key>`
    assert {key: row["href"] for key, row in rows.items()} == DOMAIN_LINKS


def test_a_source_without_a_web_link_shows_no_link(client: Any, corpus_copy: str) -> None:
    with psycopg.connect(corpus_copy) as conn:
        conn.execute("UPDATE documents SET source_url = 'javascript:alert(1)' WHERE doc_key = 'site-design'")

    html = open_sources(client, corpus_copy).content.decode()

    links = {row["id"]: row["href"] for row in source_rows(html)}
    # faq-en links, by its path; narrativa-pt has no link, and site-design's is no longer a web link
    assert links == {"faq-en": "/dash/sources#faq-en", "narrativa-pt": None, "site-design": None}
    assert "javascript:" not in html


# F05-T10 AC5: a stored `source_url`, and the link `/dash/sources` draws for it.
OWN_SITE_LINKS = [
    ("https://zorzo.dev.br/blog/x/", "/blog/x/"),
    ("HTTP://ZORZO.DEV.BR/?lang=pt#faq", "/?lang=pt#faq"),
    ("https://zorzo.dev.br", "/"),  # an empty path is the root
    ("https://zorzo.dev.br:443/x?a=1", "/x?a=1"),  # the scheme's default port
    ("https://zorzo.dev.br:8443/x", "https://zorzo.dev.br:8443/x"),  # another port is another site
    ("https://zorzo.dev.br:port/x", "https://zorzo.dev.br:port/x"),  # a port that can't be read
    ("https://zorzo.dev.br/\\evil.example", "https://zorzo.dev.br/\\evil.example"),  # `/\` reads as `//`
    ("https://zorzo.dev.br//evil.example/x", "https://zorzo.dev.br//evil.example/x"),
    ("https://www.zorzo.dev.br/x", "https://www.zorzo.dev.br/x"),  # no subdomain
    ("https://zorzo.dev.br.evil.example/x", "https://zorzo.dev.br.evil.example/x"),
    ("https://github.com/andrezorzo", "https://github.com/andrezorzo"),
    ("javascript:alert(1)", None),
]


def test_a_link_to_the_sites_own_pages_keeps_only_its_path(client: Any, corpus_copy: str) -> None:
    """So a local or preview dashboard opens its own copy of the page (LLD "Published data")."""
    for stored, link in OWN_SITE_LINKS:
        with psycopg.connect(corpus_copy, autocommit=True) as conn:
            conn.execute("UPDATE documents SET source_url = %s WHERE doc_key = %s", (stored, REMOVED_KEY))
        html = open_sources(client, corpus_copy).content.decode()

        assert {row["id"]: row["href"] for row in source_rows(html)}[REMOVED_KEY] == link, stored


# -- AC3: the interface follows `lang` --------------------------------------------------------------------

PORTUGUESE = {
    "language": "pt",
    "other": "en",
    "heading": "O que o agente usa para responder",
    "columns": "documento tipo língua data",
    "count": f"{len(FIXTURE_SOURCES)} fontes · versão do corpus",
    "not": "What the agent answers from",
}
ENGLISH = {
    "language": "en",
    "other": "pt",
    "heading": "What the agent answers from",
    "columns": "document kind language date",
    "count": f"{len(FIXTURE_SOURCES)} sources · corpus version",
    "not": "O que o agente usa para responder",
}
LANGS = [
    ("pt", PORTUGUESE),
    ("en", ENGLISH),
    (None, ENGLISH),
    ("xx", ENGLISH),
    ("PT", ENGLISH),
    ("", ENGLISH),
]


@pytest.mark.parametrize(("lang", "expected"), LANGS, ids=[f"lang={lang}" for lang, _ in LANGS])
def test_the_interface_follows_lang(
    client: Any, fixture_database: str, lang: str | None, expected: dict[str, str]
) -> None:
    """`?lang=pt` is Portuguese; `en`, a missing or any other value is English; titles and kinds stay as
    stored."""
    response = open_sources(client, fixture_database, lang)

    assert response.status_code == 200
    assert response["Content-Language"] == expected["language"]
    html = response.content.decode()
    assert f'<html lang="{expected["language"]}">' in html
    assert f'href="?lang={expected["other"]}"' in html  # the same page in the other language
    text = visible_text(html)
    assert expected["heading"] in text
    assert expected["columns"] in text
    assert expected["count"] in text
    assert expected["not"] not in text
    for row, (_, title, kind, *_) in zip(source_rows(html), FIXTURE_SOURCES, strict=True):
        assert row["text"].startswith(f"{title} {kind} ")


@pytest.mark.parametrize(("lang", "count"), [("en", "1 source"), ("pt", "1 fonte")], ids=["en", "pt"])
def test_one_source_is_counted_in_the_singular(
    client: Any, fresh_database: str, tmp_path: Path, lang: str, count: str
) -> None:
    one = tmp_path / "corpus"
    one.mkdir()
    shutil.copy(FIXTURE_CORPUS / "faq-en.md", one)
    version = ingest_candidate(fresh_database, tmp_path / "data", one)
    activated = run_ingest(fresh_database, tmp_path / "data", "--activate-version", str(version))
    assert activated.returncode == 0, activated.stdout + activated.stderr

    text = visible_text(open_sources(client, fresh_database, lang).content.decode())

    assert f"{count} · " in text
    assert f"{count}s" not in text  # not "1 sources" or "1 fontes"


def test_the_sources_tab_shows_as_active(client: Any, fixture_database: str) -> None:
    html = open_sources(client, fixture_database).content.decode()

    tabs = re.findall(r'<a class="tab[^"]*"[^>]*>', html)
    current = [tab for tab in tabs if 'aria-current="page"' in tab]
    assert len(current) == 1 and "is-active" in current[0] and "/dash/sources" in current[0]
