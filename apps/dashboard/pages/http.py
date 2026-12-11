"""What every dashboard page response carries: the language it was rendered in and the edge cache's `max-age`
(`DASH_CACHE_TTL`, LLD "Dashboard pages")."""

from collections.abc import Callable
from typing import Any

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import translation
from django.utils.cache import patch_cache_control

from pages.language import page_language

HTTP_OK = 200


def public_page(response: HttpResponse, lang: str) -> HttpResponse:
    response["Content-Language"] = lang
    patch_cache_control(response, public=True, max_age=settings.DASH_CACHE_TTL)
    return response


def render_public(
    request: HttpRequest, template: str, context: Callable[[], dict[str, Any]], status: int = HTTP_OK
) -> HttpResponse:
    """`template` rendered in the page's language (`page_language`), as a public page. `context` builds the
    template's context; it is called in that language, since it formats and translates text."""
    lang = page_language(request)
    with translation.override(lang):
        response = render(request, template, context(), status=status)
    return public_page(response, lang)
