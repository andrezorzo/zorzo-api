"""Shared by the dashboard page tests: Django's test client and the text a reader sees (F02-T01)."""

from collections.abc import Iterator
from html.parser import HTMLParser
from typing import Any

import pytest

from tests.conftest import bind_dashboard

PLAIN_STATIC_STORAGE = "django.contrib.staticfiles.storage.StaticFilesStorage"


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
