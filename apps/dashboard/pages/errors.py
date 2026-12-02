"""The public process's error handlers (`handler400/403/404/500` in `rag_dashboard.urls`).

Django's default error views carry `requires_csrf_token`, which on a malformed `csrftoken` cookie answers with
a new one and `Vary: Cookie`; on a public path that would reach the edge cache (F02-T10). These carry no CSRF
handling. All four are plain text, with no database, template or request data read, so they answer whatever
failed (a 404 reads no query, so a flood of parameters stays a 404); the dashboard's own 404 and 410 (an
unknown or expired trace) are its views', as before.
"""

from typing import Any

from django.http import HttpRequest, HttpResponse

STATUS_BAD_REQUEST = 400
STATUS_FORBIDDEN = 403
STATUS_NOT_FOUND = 404
STATUS_SERVER_ERROR = 500
PLAIN_TEXT = "text/plain; charset=utf-8"


def _plain(status: int, text: str) -> HttpResponse:
    return HttpResponse(text, status=status, content_type=PLAIN_TEXT)


def page_not_found(request: HttpRequest, exception: Exception) -> HttpResponse:
    return _plain(STATUS_NOT_FOUND, "Not found")


def bad_request(request: HttpRequest, exception: Exception) -> HttpResponse:
    return _plain(STATUS_BAD_REQUEST, "Bad request")


def permission_denied(request: HttpRequest, exception: Exception) -> HttpResponse:
    return _plain(STATUS_FORBIDDEN, "Forbidden")


def server_error(request: HttpRequest, *args: Any) -> HttpResponse:
    return _plain(STATUS_SERVER_ERROR, "Server error")
