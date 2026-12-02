"""What every dashboard page response carries: the language it was rendered in and the edge cache's `max-age`
(`DASH_CACHE_TTL`, LLD "Dashboard pages")."""

from django.conf import settings
from django.http import HttpResponse
from django.utils.cache import patch_cache_control


def public_page(response: HttpResponse, lang: str) -> HttpResponse:
    response["Content-Language"] = lang
    patch_cache_control(response, public=True, max_age=settings.DASH_CACHE_TTL)
    return response
