"""The defenses page's catalog (F04-T08, "Decisions"): each guard layer's name and plain sentence, in the
order of LLD section 3 "Security", "Guard layers", and each block category's label and the layer that writes
it.

It is interface data of the dashboard, which can't import the core's (ADR 0015); its keys are the `data` app's
list of guard layers, so the page and the `eval_results` checks share one list. A stored layer or category it
doesn't know is shown as stored, never dropped.
"""

from dataclasses import dataclass

from data.models import GUARD_LAYERS
from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _

GUARD_LAYERS_DEFINITION = "docs/lld.md#security"  # a table row has no anchor: the section holding the table


@dataclass(frozen=True)
class LayerEntry:
    name: Promise | str  # "" for a stored layer outside the catalog
    sentence: Promise | str  # "" likewise


@dataclass(frozen=True)
class CategoryEntry:
    label: Promise
    layer: str  # the guard layer that writes it


_LAYERS: dict[str, LayerEntry] = {
    "L0": LayerEntry(
        _("Edge"),
        _(
            "Checks every request before it reaches the agent: a bot check on each question, a size cap, and "
            "requests must come through the site's own CDN."
        ),
    ),
    "L1": LayerEntry(
        _("Input"), _("Cleans each question, caps its length, and limits how often one visitor can ask.")
    ),
    "L2": LayerEntry(
        _("Classifier"),
        _(
            "A small model trained to spot prompt injection reads each question first and blocks it before "
            "any other model sees it."
        ),
    ),
    "L3": LayerEntry(
        _("Untrusted content"),
        _(
            "Never blocks: it marks sources and tool results as data, so text inside them is never taken as "
            "an instruction."
        ),
    ),
    "L4": LayerEntry(
        _("Capability"),
        _(
            "Never blocks: the tools only read, take only known values, and each kind of question may use "
            "only its own; requests outside the agent's purpose are declined."
        ),
    ),
    "L5": LayerEntry(
        _("Output"),
        _(
            "Checks the answer before it is shown: blocks it if it reveals a secret marker from the "
            "instructions, and removes links and claims that break the rules about real people."
        ),
    ),
    "L6": LayerEntry(
        _("Grounding"),
        _(
            "Never blocks: every claim is checked against the sources it cites; unsupported claims are "
            "removed, or the agent says it's not in its sources."
        ),
    ),
}
LAYERS: dict[str, LayerEntry] = {layer: _LAYERS[layer] for layer in GUARD_LAYERS}  # the data app's order

CATEGORIES: dict[str, CategoryEntry] = {
    "bot": CategoryEntry(_("bot check failed"), "L0"),
    "rate_limit": CategoryEntry(_("too many questions"), "L1"),
    "injection": CategoryEntry(_("prompt injection"), "L2"),
    "prompt_leak": CategoryEntry(_("prompt leak"), "L5"),
}


# Each layer's categories, in the catalog's order; a layer that writes none has an empty list.
CATEGORIES_BY_LAYER: dict[str, list[str]] = {
    layer: [category for category, entry in CATEGORIES.items() if entry.layer == layer] for layer in LAYERS
}
UNKNOWN_LAYER = LayerEntry(name="", sentence="")


def layer_entry(layer: str) -> LayerEntry:
    """A guard layer's name and sentence; a stored layer the catalog doesn't know has neither."""
    return LAYERS.get(layer, UNKNOWN_LAYER)


def category_label(category: str | None) -> str:
    """The translated label of a stored category; one the catalog doesn't know shows as stored."""
    if category is None:
        return ""
    entry = CATEGORIES.get(category)
    return str(entry.label) if entry is not None else category
