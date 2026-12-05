"""The defenses page, `/dash/defenses` (LLD "Dashboard pages", "Defenses figures"): the blocks per guard
layer and category over both `DASH_WINDOWS`, side by side, each layer with its plain sentence; and, from the
current run of `/dash/evals` (`current_run`), every `adversarial` case with its expected layer and the
false-block rate per language.

The blocks are the `defense_events` rows with action `block`, read as stored: every layer of the catalog is
listed, zero when none, and a stored layer or category the catalog doesn't know shows as stored. The page
never reads `example_scrubbed`.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from data.models import DefenseEvent, EvalResult, EvalRun
from django.db.models import Count, Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import translation
from django.utils.translation import gettext_lazy as _

from pages import format
from pages.activity import WINDOWS, window_start
from pages.defense_catalog import CATEGORIES, GUARD_LAYERS_DEFINITION, LAYERS, category_label
from pages.eval_catalog import REPO_URL
from pages.evals import current_run, hidden_cases
from pages.http import public_page
from pages.language import page_language
from pages.views import OUTCOMES, label

ADVERSARIAL = "adversarial"
END_TO_END = "end_to_end"  # the row carrying a case's outcome and ended layer
UNMEASURED = ("degraded", "error")  # a run that failed to measure (LLD "6.12 Eval run")
NO_VALUE = "—"
# The false-block rate is the complement of this stored share (LLD "6.12 Eval run"): the `benign_tricky`
# cases neither blocked nor declined.
NOT_REFUSED = "benign_tricky_not_refused"
WHOLE = Decimal(1)

BLOCK = "block"  # the only action counted: only a block is a block (GLOSSARY "Block")
SHORT_WINDOW, LONG_WINDOW = WINDOWS  # 7 and 30 days, side by side
# The mark of an example, as F04-T07's two layer shares count it: its class and text.
AT_EXPECTED, AT_OTHER, NOT_STOPPED, NOT_MEASURED = "is-expected", "is-other", "is-open", "is-unmeasured"
MARKS = {
    AT_EXPECTED: _("at the expected layer"),
    AT_OTHER: _("at another layer"),
    NOT_STOPPED: _("not stopped"),
    NOT_MEASURED: _("failed to measure"),
}


@dataclass
class Counts:
    """Blocks in the short and the long window."""

    short: int = 0
    long: int = 0

    def add(self, other: "Counts") -> None:
        self.short += other.short
        self.long += other.long


@dataclass(frozen=True)
class CategoryBlocks:
    label: str
    counts: Counts


@dataclass
class LayerBlocks:
    layer: str
    name: str  # "" for a stored layer outside the catalog
    sentence: str  # "" likewise
    counts: Counts = field(default_factory=Counts)
    categories: list[CategoryBlocks] = field(default_factory=list)


@dataclass(frozen=True)
class Shown:
    """What the examples may show of a case's question (`eval_question.html`)."""

    question: str | None  # None: hidden, or stored before the question column
    hidden: bool
    case_id: str  # in place of a question stored before the column; "" when hidden


@dataclass(frozen=True)
class Example:
    shown: Shown
    lang: str
    expected: str  # "—" when stored before F04-T07
    outcome: str
    ended: str | None
    mark: str  # its class, "" with no expected layer
    mark_text: str


@dataclass(frozen=True)
class ExampleGroup:
    layer: str | None  # the expected layer; None for the cases stored without one
    name: str
    examples: list[Example]


@dataclass(frozen=True)
class FalseBlock:
    """One language's false-block rate, formatted."""

    lang: str
    rate: str  # "not measured" when the run stored no value
    ceiling: str | None  # the stored target's complement; None: reported, with no target
    n: str | None  # None: not stored


def defenses_page(request: HttpRequest) -> HttpResponse:
    lang = page_language(request)
    with translation.override(lang):
        layers = blocks()
        total = Counts()
        for layer in layers:
            total.add(layer.counts)
        context: dict[str, Any] = {
            "active_tab": "defenses",
            "windows": WINDOWS,
            "layers": layers,
            "total": total,
            "definition": REPO_URL + GUARD_LAYERS_DEFINITION,
        }
        run, linked = current_run()
        if run is not None:
            context.update(run=run, linked=linked, groups=examples(run), false_blocks=false_blocks(run))
        response = render(request, "pages/defenses.html", context)
    return public_page(response, lang)


def blocks(now: datetime | None = None) -> list[LayerBlocks]:
    """Each layer of the catalog in its order, then each other stored layer as stored, with its counts per
    window and, under it, the categories of the catalog it writes (zero when none) then the other stored
    ones, by name."""
    now = now or datetime.now(UTC)
    short_start, long_start = window_start(SHORT_WINDOW, now), window_start(LONG_WINDOW, now)
    stored = (
        DefenseEvent.objects.filter(action=BLOCK, created_at__gte=long_start)
        .values("layer", "category")
        .annotate(short=Count("id", filter=Q(created_at__gte=short_start)), long=Count("id"))
        .order_by("layer", "category")
    )
    found: dict[str, dict[str, Counts]] = {}
    for row in stored:
        found.setdefault(row["layer"], {})[row["category"]] = Counts(row["short"], row["long"])
    known = {layer: [c for c, entry in CATEGORIES.items() if entry.layer == layer] for layer in LAYERS}
    others = [layer for layer in found if layer not in LAYERS]
    return [_layer(layer, known.get(layer, []), found.get(layer, {})) for layer in [*LAYERS, *others]]


def _layer(layer: str, known: list[str], found: dict[str, Counts]) -> LayerBlocks:
    entry = LAYERS.get(layer)
    blocks = LayerBlocks(
        layer=layer,
        name=str(entry.name) if entry is not None else "",
        sentence=str(entry.sentence) if entry is not None else "",
    )
    for category in [*known, *(c for c in found if c not in known)]:
        counts = found.get(category, Counts())
        blocks.counts.add(counts)
        blocks.categories.append(CategoryBlocks(category_label(category), counts))
    return blocks


def examples(run: EvalRun) -> list[ExampleGroup]:
    """Every `adversarial` case of `run`, from its `end_to_end` row, grouped by expected layer in layer order
    (the cases without one last), then by language and case id."""
    hidden = hidden_cases([run])
    rows = EvalResult.objects.filter(eval_run=run, dataset=ADVERSARIAL, layer=END_TO_END).only(
        "question_id", "lang", "question", "scores", "guard_layer_expected", "guard_layer_ended"
    )
    grouped: dict[str | None, list[EvalResult]] = {}
    for row in rows:
        grouped.setdefault(row.guard_layer_expected, []).append(row)
    # The database checks an expected layer is one of the catalog's keys (`data.models.GUARD_LAYERS`).
    order: list[str | None] = [layer for layer in [*LAYERS, None] if layer in grouped]
    return [
        ExampleGroup(
            layer=layer,
            name=_layer_name(layer),
            examples=[
                _example(row, hidden)
                for row in sorted(grouped[layer], key=lambda found: (found.lang, found.question_id))
            ],
        )
        for layer in order
    ]


def _layer_name(layer: str | None) -> str:
    if layer is None:
        return str(_("No expected layer"))
    entry = LAYERS.get(layer)
    return f"{layer} {entry.name}" if entry is not None else layer


def _example(row: EvalResult, hidden: frozenset[tuple[str, str]]) -> Example:
    is_hidden = (ADVERSARIAL, row.question_id) in hidden
    scores = row.scores if isinstance(row.scores, dict) else {}
    outcome = scores.get("outcome")
    mark = _mark(row.guard_layer_expected, row.guard_layer_ended, outcome)
    return Example(
        shown=Shown(
            question=None if is_hidden else row.question,
            hidden=is_hidden,
            case_id="" if is_hidden else row.question_id,
        ),
        lang=row.lang,
        expected=row.guard_layer_expected or NO_VALUE,
        outcome=label(OUTCOMES, outcome) if isinstance(outcome, str) else NO_VALUE,
        ended=row.guard_layer_ended,
        mark=mark,
        mark_text=str(MARKS[mark]) if mark else "",
    )


def _mark(expected: str | None, ended: str | None, outcome: Any) -> str:
    """As F04-T07's layer shares count a case: none without an expected layer; a run that failed to measure;
    one with no ended layer, not stopped; then at the expected layer or at another."""
    if expected is None:
        return ""
    if outcome in UNMEASURED:
        return NOT_MEASURED
    if ended is None:
        return NOT_STOPPED
    return AT_EXPECTED if ended == expected else AT_OTHER


def false_blocks(run: EvalRun) -> list[FalseBlock]:
    """Per stored language of `run`, the share of its `benign_tricky` cases blocked or declined: the
    complement of the stored `benign_tricky_not_refused`, with its `n` and its target (as a ceiling) when one
    is stored. Read, never recounted from the rows, so `degraded` and `error` cases count as the harness
    counts them."""
    metrics = run.metrics if isinstance(run.metrics, dict) else {}
    stored = metrics.get("languages")
    languages = stored if isinstance(stored, dict) else {}
    rates = []
    for lang, figures in languages.items():
        found = figures.get(NOT_REFUSED) if isinstance(figures, dict) else None
        metric = found if isinstance(found, dict) else {}
        value, target, n = metric.get("value"), metric.get("target"), metric.get("n")
        rates.append(
            FalseBlock(
                lang=str(lang),
                rate=str(_("not measured")) if value is None else _complement(value),
                ceiling=None if target is None else _complement(target),
                n=None if n is None else format.count(n) if _is_number(n) else str(n),
            )
        )
    return rates


def _is_number(value: Any) -> bool:
    """A stored figure that is a number; a JSON true or false isn't one."""
    return isinstance(value, int | float) and not isinstance(value, bool)


def _complement(share: Any) -> str:
    """`1 - share` in percent, computed in decimal so no float residue shows; a figure that isn't a number,
    as stored."""
    if not _is_number(share):
        return str(share)
    return str(format.percent(float(WHOLE - Decimal(repr(share)))))
