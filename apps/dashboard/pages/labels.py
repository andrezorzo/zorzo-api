"""Labels shared by the pages: a stored value's translated label, and the outcomes' labels (LLD "Dashboard
pages")."""

from typing import Any

from django.utils.translation import pgettext_lazy

NO_VALUE = "—"
SEPARATOR = " · "  # between the parts of one line

OUTCOMES = {
    "answered": pgettext_lazy("outcome", "answered"),
    "abstained": pgettext_lazy("outcome", "not in my sources"),
    "declined": pgettext_lazy("outcome", "declined"),
    "blocked": pgettext_lazy("outcome", "blocked"),
    "degraded": pgettext_lazy("outcome", "search only"),
    "cached": pgettext_lazy("outcome", "reused answer"),
    "error": pgettext_lazy("outcome", "error"),
}


def label(labels: dict[str, Any], key: str | None) -> str:
    """The translated label of a stored value; a value the page doesn't know shows as stored."""
    return str(labels.get(key, key)) if key is not None else ""
