"""The sources page, `/dash/sources` (LLD "Dashboard pages"): the documents of the active corpus version, the
agent's sources, read from the database only.

A title links to the document's stored `source_url`, never to a link the page builds (F02-T09, "Decisions"),
and only when that URL is `http` or `https`.
"""

from dataclasses import dataclass
from typing import Any

from data.models import Document
from django.http import HttpRequest, HttpResponse

from pages.format import web_link
from pages.http import render_public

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
    return render_public(request, "pages/sources.html", _sources_context)


def _sources_context() -> dict[str, Any]:
    documents = list(Document.objects.filter(corpus_version__status="active").order_by("doc_key"))
    return {
        "sources": [_source(document) for document in documents],
        "version": documents[0].corpus_version_id if documents else None,
        "active_tab": "sources",
    }


def _source(document: Document) -> _Source:
    return _Source(
        doc_key=document.doc_key,
        title=document.title,
        url=web_link(document.source_url),
        kind=document.kind,
        lang=document.lang,
        updated=document.updated.isoformat() if document.updated is not None else NO_DATE,
    )
