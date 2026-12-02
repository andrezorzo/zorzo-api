"""The sources page, `/dash/sources` (LLD "Dashboard pages"): the documents of the active corpus version, the
agent's sources, read from the database only.

A title links to the document's stored `source_url`, never to a link the page builds (F02-T09, "Decisions"),
and only when that URL is `http` or `https`.
"""

from dataclasses import dataclass
from urllib.parse import urlsplit

from data.models import Document
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import translation

from pages.http import public_page
from pages.language import page_language

WEB_SCHEMES = ("http", "https")
NO_DATE = "—"


@dataclass(frozen=True)
class _Source:
    doc_key: str
    title: str
    url: str | None
    kind: str
    lang: str
    updated: str


def sources_page(request: HttpRequest) -> HttpResponse:
    lang = page_language(request)
    with translation.override(lang):
        documents = list(Document.objects.filter(corpus_version__status="active").order_by("doc_key"))
        context = {
            "sources": [_source(document) for document in documents],
            "version": documents[0].corpus_version_id if documents else None,
            "active_tab": "sources",
        }
        response = render(request, "pages/sources.html", context)
    return public_page(response, lang)


def _source(document: Document) -> _Source:
    return _Source(
        doc_key=document.doc_key,
        title=document.title,
        url=_web_link(document.source_url),
        kind=document.kind,
        lang=document.lang,
        updated=document.updated.isoformat() if document.updated is not None else NO_DATE,
    )


def _web_link(url: str | None) -> str | None:
    """The stored URL when it is a web link; any other scheme (`javascript:`, `data:`) gets no link."""
    if url is None:
        return None
    return url if urlsplit(url).scheme in WEB_SCHEMES else None
