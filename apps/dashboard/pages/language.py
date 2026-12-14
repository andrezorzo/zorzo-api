"""The interface language of a page: the `lang` query parameter, English when missing or invalid (spec,
"Language"). No cookie and no `Accept-Language`, so each language is its own edge cache entry."""

from django.http import HttpRequest

PAGE_LANGUAGES = ("en", "pt")
DEFAULT_LANGUAGE = "en"
# The site's home page in each language (F05-T10): `/?lang=en`, not `/`, since the root's script would send a
# reader with a saved Portuguese choice to `/pt/`; `/pt/` with no redirect hop (LLD "Dashboard pages").
HOME_URLS = {"en": "/?lang=en", "pt": "/pt/"}


def page_language(request: HttpRequest) -> str:
    lang = request.GET.get("lang")
    return lang if lang in PAGE_LANGUAGES else DEFAULT_LANGUAGE
