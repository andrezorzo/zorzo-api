"""What every dashboard page response carries: the language it was rendered in and the edge cache's `max-age`
(`DASH_CACHE_TTL`, LLD "Dashboard pages"); a trace page caps it at the time left to its expiry (F02-T34)."""

from collections.abc import Callable
from typing import Any

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import translation
from django.utils.cache import patch_cache_control

from pages.language import HOME_URLS, page_language

HTTP_OK = 200


def public_page(response: HttpResponse, lang: str, max_age: int | None = None) -> HttpResponse:
    """`max_age` None is `DASH_CACHE_TTL`."""
    response["Content-Language"] = lang
    max_age = settings.DASH_CACHE_TTL if max_age is None else max_age
    patch_cache_control(response, public=True, max_age=max_age)
    return response


def render_public(
    request: HttpRequest,
    template: str,
    context: Callable[[], dict[str, Any]],
    status: int = HTTP_OK,
    max_age: int | None = None,
) -> HttpResponse:
    """`template` rendered in the page's language (`page_language`), as a public page. `context` builds the
    template's context; it is called in that language, since it formats and translates text. The template also
    gets `home_url`, the site's home page in that language (the brand's and the notice page's link)."""
    lang = page_language(request)
    with translation.override(lang):
        response = render(request, template, {**context(), "home_url": HOME_URLS[lang]}, status=status)
    return public_page(response, lang, max_age)
