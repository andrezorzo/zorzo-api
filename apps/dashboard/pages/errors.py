"""The public process's error handlers (`handler400/403/404/500` in `rag_dashboard.urls`).

Django's default error views carry `requires_csrf_token`, which on a malformed `csrftoken` cookie answers with
a new one and `Vary: Cookie`; on a public path that would reach the edge cache (F02-T10). These carry no CSRF
handling. The 404 is the dashboard's notice page, like an expired trace's; the others are plain text, with no
database or template, so they render whatever failed.
"""

from typing import Any

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import translation
from django.utils.translation import gettext_lazy as _

from pages.http import public_page
from pages.language import page_language

STATUS_BAD_REQUEST = 400
STATUS_FORBIDDEN = 403
STATUS_NOT_FOUND = 404
STATUS_SERVER_ERROR = 500
PLAIN_TEXT = "text/plain; charset=utf-8"
NOT_FOUND = (
    _("Page not found"),
    _("This page doesn't exist"),
    _("The link may be wrong, or the page moved."),
)


def page_not_found(request: HttpRequest, exception: Exception) -> HttpResponse:
    lang = page_language(request)
    with translation.override(lang):
        title, heading, body = NOT_FOUND
        context = {"title": title, "heading": heading, "body": body}
        response = render(request, "pages/notice.html", context, status=STATUS_NOT_FOUND)
    return public_page(response, lang)


def _plain(status: int, text: str) -> HttpResponse:
    return HttpResponse(text, status=status, content_type=PLAIN_TEXT)


def bad_request(request: HttpRequest, exception: Exception) -> HttpResponse:
    return _plain(STATUS_BAD_REQUEST, "Bad request")


def permission_denied(request: HttpRequest, exception: Exception) -> HttpResponse:
    return _plain(STATUS_FORBIDDEN, "Forbidden")


def server_error(request: HttpRequest, *args: Any) -> HttpResponse:
    return _plain(STATUS_SERVER_ERROR, "Server error")
