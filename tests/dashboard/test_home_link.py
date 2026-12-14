"""F05-T10 AC4, the dashboard's half: every public page's brand links to the site's home page in the page's
language, and the notice page's own link points to the same address (LLD "Dashboard pages", "Language")."""

import re
import uuid
from collections.abc import Iterator
from typing import Any

import psycopg
import pytest

from tests.conftest import create_migrated_database, drop_database
from tests.dashboard.conftest import dashboard_client, insert_public_trace, open_page

HOME = {"en": "/?lang=en", "pt": "/pt/"}
LANGS = [("en", "en"), ("pt", "pt"), (None, "en"), ("xx", "en"), ("PT", "en")]
BRAND = re.compile(r'<div class="brand">(.*?)</div>', re.S)
BRAND_LINK = re.compile(r'<a class="brand-home" href="([^"]*)">zorzo\.dev\.br</a>')
NOTICE_LINK = re.compile(r'<a class="more" href="([^"]*)">')
PAGES = ["/dash/", "/dash/evals", "/dash/defenses", "/dash/sources", "trace", "notice"]


@pytest.fixture(scope="module")
def database() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


@pytest.fixture(scope="module")
def client(database: str, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    with dashboard_client(database, tmp_path_factory) as client:
        yield client


@pytest.fixture(scope="module")
def paths(database: str) -> dict[str, str]:
    """Each page's path; a trace that exists, and the notice of one that doesn't."""
    with psycopg.connect(database) as conn:
        trace = insert_public_trace(conn)
    fixed = {page: page for page in PAGES if page.startswith("/")}
    return fixed | {"trace": f"/dash/t/{trace}", "notice": f"/dash/t/{uuid.uuid4()}"}


@pytest.mark.parametrize("page", PAGES)
@pytest.mark.parametrize(("lang", "shown"), LANGS, ids=[f"lang={lang}" for lang, _ in LANGS])
def test_every_pages_brand_links_home_in_its_language(
    client: Any, database: str, paths: dict[str, str], page: str, lang: str | None, shown: str
) -> None:
    response = open_page(client, paths[page], database, lang)

    assert response.status_code == (404 if page == "notice" else 200)
    assert response["Content-Language"] == shown
    html = response.content.decode()
    [brand] = BRAND.findall(html)
    assert BRAND_LINK.findall(brand) == [HOME[shown]]
    assert "dashboard" in brand or "painel" in brand  # the rest of the brand stays text
    if page == "notice":
        assert NOTICE_LINK.findall(html) == [HOME[shown]]
