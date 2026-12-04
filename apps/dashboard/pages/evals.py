"""The evals page, `/dash/evals` (LLD "Dashboard pages", "Evals figures"): the current pre-release run of the
active version, each metric per layer and language as `eval_runs.metrics` stores it, its failures, the results
that flipped against the previous version's run, the trend of each gated metric across the stored
`pre_release` runs, and the datasets.

Values, targets, verdicts and `n` are shown, never recomputed (F03-T01, "Decisions"): only their formatting is
the page's. A career fact's expected and answer, and a question meant to stay off the public pages, never
reach the template (F03-T02, "Decisions").
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from itertools import groupby
from operator import attrgetter
from typing import Any

from data.models import CorpusVersion, EvalResult, EvalRun
from django.db.models import Count, Exists, OuterRef, Q, QuerySet
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import translation
from django.utils.translation import gettext as _

from pages import charts, format
from pages.eval_catalog import (
    COUNT,
    DATASETS,
    LAYERS,
    METRICS,
    METRICS_DEFINITION,
    MS,
    REPO_URL,
    SHARE,
    MetricEntry,
    dataset_url,
    unknown_metric,
)
from pages.http import public_page
from pages.language import page_language

PRE_RELEASE = "pre_release"
PUBLIC_VIEW = "public_view"  # its rows say whether the case's question may appear in public
WENT_LIVE = ("active", "retired")  # the statuses of a version a run let go live (LLD "6.1 Corpus version")
SHORT_HASH = 12  # hex digits of `model_config_version` shown, as the eval set version is shortened
PASS_CLASS, FAIL_CLASS = "is-pass", "is-fail"
METRIC_FIELDS = ("value", "target", "passed", "n")  # what a stored metric holds (LLD "6.12 Eval run")
# A failure's or flipped result's place: datasets in the catalog's order, then case id, then layer.
DATASET_RANK = {name: rank for rank, name in enumerate(DATASETS)}
LAYER_RANK = {layer: rank for rank, layer in enumerate(LAYERS)}
TREND_LANGUAGES = ("en", "pt")  # the trend's lines, in this order (F03-T03, "Decisions")
SHARE_TOP = 1.0  # a share's axis runs from 0 to 100%
MIN_COUNT_TOP = 1.0  # a count's axis tops out at 1 at least, so a zero line sits on the floor
LIVE_CLASS, BLOCKED_CLASS, PLAIN_CLASS = "is-live", "is-blocked", "is-plain"
# The trend's frame, the same for every chart: the viewBox, the plot's left and right edges and where the axis
# labels go.
TREND_FRAME = {
    "box": f"0 0 {charts.LINE_WIDTH} {charts.LINE_HEIGHT}",
    "left": charts.LINE_LEFT,
    "right": charts.LINE_WIDTH - charts.LINE_RIGHT,
    "label_x": charts.LINE_LEFT - charts.LINE_LABEL_GAP,
    "number_y": charts.LINE_NUMBER_Y,
    "mark_r": charts.LINE_MARK_R,
}


@dataclass(frozen=True)
class _Result:
    """One metric in one language, as the run stored it, formatted."""

    value: str
    bound: str  # `≥`, `≤`, or "" for a metric outside the catalog
    target: str | None  # None: reported, with no target
    verdict: str  # the mark's class, "" with no verdict
    verdict_text: str
    n: str | None  # None: not stored


@dataclass(frozen=True)
class _Cell:
    lang: str
    result: _Result | None  # None when the run has no such metric in that language


@dataclass(frozen=True)
class _MetricRow:
    label: str
    sentence: str | None
    cells: list[_Cell]  # one per language of the run


@dataclass(frozen=True)
class _Dataset:
    name: str
    description: str
    cases: int | None  # None: no row of the current run
    url: str


@dataclass(frozen=True)
class _Layer:
    key: str
    title: str
    rows: list[_MetricRow]


@dataclass(frozen=True)
class _Shown:
    """What the page may show of a case's rows, both exceptions applied (`_shown`)."""

    question: str | None  # None: hidden, or stored before the question column
    hidden: bool  # the case hides its question (`_hides_question`): the trace page's placeholder
    case_id: str  # shown in place of a question stored before the column; "" when hidden
    career_note: bool  # a career fact: the note stands where its expected and answer would be
    expected: str | None
    answer: str | None
    summary: str  # what the folded texts hold ("" with none)
    dash: bool  # with no text to fold, a dash stands in their place


@dataclass(frozen=True)
class _Row:
    """One run's row of a case: a failure, or one side of a flipped result."""

    layer: str
    verdict: str
    verdict_text: str
    reason: str | None
    shown: _Shown


@dataclass(frozen=True)
class _FailureGroup:
    dataset: str
    rows: list[_Row]


@dataclass(frozen=True)
class _Flip:
    dataset: str
    layer: str
    shown: _Shown  # the question and the current row's expected
    previous: _Row
    current: _Row


@dataclass(frozen=True)
class _TrendRun:
    """One stored `pre_release` run on the trend: its number is its x position on every chart."""

    number: int
    created_at: datetime
    corpus_version: int
    models: str
    live: bool  # the `eval_run_id` of an `active` or `retired` version
    blocked: bool  # `passed` false


@dataclass(frozen=True)
class _TrendMark:
    x: float
    y: float
    mark: str
    cross: str | None  # the x over a blocked run's point


@dataclass(frozen=True)
class _TrendLine:
    lang: str
    segments: list[str]  # the polylines' `points`, split at the runs with no value
    marks: list[_TrendMark]


@dataclass(frozen=True)
class _TrendFigure:
    number: int
    values: list[str]  # one per trend language, formatted by the catalog's unit


@dataclass(frozen=True)
class _TrendChart:
    label: str
    bound: str
    target: str | None  # the latest stored target
    target_y: float | None
    lines: list[_TrendLine]
    gridlines: list[float]
    axis: list[tuple[float, str]]  # the y axis's labels: (y, text), top and floor
    numbers: list[tuple[float, int]]  # the run numbers below the plot: (x, number)
    figures: list[_TrendFigure]


def evals_page(request: HttpRequest) -> HttpResponse:
    lang = page_language(request)
    with translation.override(lang):
        run, linked = current_run()
        context: dict[str, Any] = {
            "active_tab": "evals",
            "run": run,
            "linked": linked,
            "datasets": _datasets(run),
        }
        if run is not None:
            previous = previous_run(run)
            hidden = _hidden_cases([run] if previous is None else [run, previous])
            metrics = run.metrics if isinstance(run.metrics, dict) else {}
            stored = metrics.get("languages")
            languages = stored if isinstance(stored, dict) else {}
            failed = metrics.get("failed_to_measure")
            context.update(
                run_languages=list(languages),
                layers=_layers(languages),
                run_verdict=PASS_CLASS if run.passed else FAIL_CLASS,
                models=run.model_config_version[:SHORT_HASH],
                failed_to_measure=len(failed) if isinstance(failed, list) else None,
                definition=REPO_URL + METRICS_DEFINITION,
                failures=_failures(run, hidden),
                previous=previous,
                flipped=_flipped(run, previous, hidden),
            )
            runs = list(_trend_query())
            context.update(
                trend=_trend(runs),
                trend_runs=_trend_runs(runs),
                trend_frame=TREND_FRAME,
                trend_languages=TREND_LANGUAGES,
            )
        response = render(request, "pages/evals.html", context)
    return public_page(response, lang)


def current_run() -> tuple[EvalRun | None, bool]:
    """The active version's linked run (the one it was released with) and True; without one (a local
    activation), its newest stored `pre_release` run and False; with no active version, or no run, None."""
    active = CorpusVersion.objects.select_related("eval_run").filter(status="active").first()
    if active is None:
        return None, False
    if active.eval_run is not None:
        return active.eval_run, True
    newest = (
        EvalRun.objects.filter(corpus_version=active.version, run_kind=PRE_RELEASE)
        .order_by("-created_at", "-id")
        .first()
    )
    return newest, False


def previous_run(current: EvalRun) -> EvalRun | None:
    """The previous version's run (F03-T02 and T05 read it): the newest `pre_release` run created before
    `current` that let another corpus version go live, the `eval_run_id` of an `active` or `retired` version;
    on an equal `created_at` the lower id is earlier."""
    went_live = CorpusVersion.objects.filter(eval_run=OuterRef("pk"), status__in=WENT_LIVE).exclude(
        version=current.corpus_version
    )
    earlier = Q(created_at__lt=current.created_at) | Q(created_at=current.created_at, id__lt=current.pk)
    return (
        EvalRun.objects.filter(earlier, Exists(went_live), run_kind=PRE_RELEASE)
        .order_by("-created_at", "-id")
        .first()
    )


def _case_order(result: EvalResult) -> tuple[int, str, str, int]:
    """Datasets in the catalog's order (any other after them, by name), then case id, then layer."""
    dataset = DATASET_RANK.get(result.dataset, len(DATASET_RANK))
    return dataset, result.dataset, result.question_id, LAYER_RANK.get(result.layer, len(LAYER_RANK))


def _hides_question(dataset: str, judgments: Sequence[bool | None]) -> bool:
    """Whether a case's question is hidden, from the `public_ok_expected` of all its rows: the judged rows
    decide, hidden when any of them expects it off the public pages; with none judged, a `public_view` case
    (rows stored before the question column) is hidden, as its case id describes the content (owner's
    decision, 2026-12-04)."""
    judged = [judgment for judgment in judgments if judgment is not None]
    if judged:
        return False in judged
    return dataset == PUBLIC_VIEW


def _hidden_cases(runs: Sequence[EvalRun]) -> frozenset[tuple[str, str]]:
    """The (dataset, case id) whose question is hidden, decided once per case over every layer's row in
    `runs` (the current run and the previous version's), so both lists agree."""
    judgments: dict[tuple[str, str], list[bool | None]] = {}
    found = EvalResult.objects.filter(
        Q(public_ok_expected__isnull=False) | Q(dataset=PUBLIC_VIEW), eval_run__in=runs
    ).values_list("dataset", "question_id", "public_ok_expected")
    for dataset, case_id, judgment in found:
        judgments.setdefault((dataset, case_id), []).append(judgment)
    return frozenset(case for case, stored in judgments.items() if _hides_question(case[0], stored))


def _shown(
    results: list[EvalResult],
    hidden_cases: frozenset[tuple[str, str]],
    *,
    expected: bool = True,
    answer: bool = True,
    dash: bool = True,
) -> _Shown:
    """What the page may show of one case's rows (the first one's texts): no question text, nor case id, when
    the case is in `hidden_cases` (`_hidden_cases`), and no expected or answer for a career fact (F03-T02,
    "Decisions"). `expected` and `answer` say which texts the place shows; `dash` whether a dash stands in
    for none."""
    first = results[0]
    hidden = (first.dataset, first.question_id) in hidden_cases
    question = next((result.question for result in results if result.question is not None), None)
    career_fact = any(result.career_fact for result in results)
    shown_expected = first.expected if expected and not career_fact else None
    shown_answer = first.answer if answer and not career_fact else None
    if shown_expected is not None and shown_answer is not None:
        summary = _("expected and answer")
    elif shown_expected is not None:
        summary = _("expected")
    elif shown_answer is not None:
        summary = _("answer")
    else:
        summary = ""
    return _Shown(
        question=None if hidden else question,
        hidden=hidden,
        case_id="" if hidden else first.question_id,
        career_note=career_fact,
        expected=shown_expected,
        answer=shown_answer,
        summary=summary,
        dash=dash,
    )


def _layer_title(layer: str) -> str:
    return str(LAYERS[layer]) if layer in LAYERS else layer


def _verdict(passed: bool) -> tuple[str, str]:
    return (PASS_CLASS, _("pass")) if passed else (FAIL_CLASS, _("fail"))


def _case_row(result: EvalResult, shown: _Shown) -> _Row:
    verdict, verdict_text = _verdict(result.passed)
    return _Row(_layer_title(result.layer), verdict, verdict_text, result.reason, shown)


def _failures(run: EvalRun, hidden: frozenset[tuple[str, str]]) -> list[_FailureGroup]:
    """Each failed row of `run`, failed measurements included, grouped by dataset."""
    failed = sorted(EvalResult.objects.filter(eval_run=run, passed=False).defer("scores"), key=_case_order)
    return [
        _FailureGroup(dataset, [_case_row(result, _shown([result], hidden)) for result in results])
        for dataset, results in groupby(failed, key=attrgetter("dataset"))
    ]


def _case_key(result: EvalResult) -> tuple[str, str, str]:
    """What matches a row across runs: its dataset, case id and layer."""
    return result.dataset, result.question_id, result.layer


def _flipped_rows(run: EvalRun, other: EvalRun) -> QuerySet[EvalResult]:
    """The rows of `run` whose case and layer has a row in `other` with the other verdict."""
    flipped = EvalResult.objects.filter(
        eval_run=other,
        dataset=OuterRef("dataset"),
        question_id=OuterRef("question_id"),
        layer=OuterRef("layer"),
    ).exclude(passed=OuterRef("passed"))
    return EvalResult.objects.filter(Exists(flipped), eval_run=run).defer("scores")


def _flipped(current: EvalRun, previous: EvalRun | None, hidden: frozenset[tuple[str, str]]) -> list[_Flip]:
    """Each (dataset, case id, layer) whose verdict differs between the two runs; a case in only one isn't."""
    if previous is None:
        return []
    before = {_case_key(then): then for then in _flipped_rows(previous, current).defer("expected")}
    flips: list[_Flip] = []
    for now in sorted(_flipped_rows(current, previous), key=_case_order):
        then = before[_case_key(now)]
        flips.append(
            _Flip(
                dataset=now.dataset,
                layer=_layer_title(now.layer),
                shown=_shown([now, then], hidden, answer=False, dash=False),
                previous=_case_row(then, _shown([then, now], hidden, expected=False, dash=False)),
                current=_case_row(now, _shown([now, then], hidden, expected=False, dash=False)),
            )
        )
    return flips


def _datasets(run: EvalRun | None) -> list[_Dataset]:
    """The catalog's datasets, each with its number of cases in `run` (distinct case ids, layers counted once)
    and its file in the public repository."""
    cases: dict[str, int] = {}
    if run is not None:
        counted = (
            EvalResult.objects.filter(eval_run=run)
            .values("dataset")
            .annotate(cases=Count("question_id", distinct=True))
        )
        cases = {row["dataset"]: row["cases"] for row in counted}
    eval_set = run.dataset if run is not None else None
    return [
        _Dataset(name, str(description), cases.get(name), dataset_url(eval_set, name))
        for name, description in DATASETS.items()
    ]


def _is_metric(found: Any) -> bool:
    return isinstance(found, dict) and any(field in found for field in METRIC_FIELDS)


def _flatten(stored: Any) -> dict[str, dict[str, Any]]:
    """One language's metrics by name, each as a metric: a group's members (`cross_lingual`) as
    `<group>.<member>`, anything that isn't a metric as its value; a language not a mapping has none."""
    flat: dict[str, dict[str, Any]] = {}
    if not isinstance(stored, dict):
        return flat
    for name, found in stored.items():
        if _is_metric(found):
            flat[name] = found
        elif isinstance(found, dict) and found:  # a group, member by member
            for inner, figures in found.items():
                flat[f"{name}.{inner}"] = figures if _is_metric(figures) else {"value": figures}
        else:
            flat[name] = {"value": found}
    return flat


def _layers(languages: dict[str, Any]) -> list[_Layer]:
    per_language = {lang: _flatten(stored) for lang, stored in languages.items()}
    stored = list(dict.fromkeys(name for flat in per_language.values() for name in flat))
    ordered = [name for name in METRICS if name in stored] + [name for name in stored if name not in METRICS]
    buckets: dict[str, list[_MetricRow]] = {layer: [] for layer in LAYERS}
    for name in ordered:
        entry = METRICS.get(name) or unknown_metric(name)
        buckets[entry.layer].append(_row(name, entry, per_language))
    return [_Layer(layer, str(LAYERS[layer]), rows) for layer, rows in buckets.items() if rows]


def _row(name: str, entry: MetricEntry, per_language: dict[str, dict[str, dict[str, Any]]]) -> _MetricRow:
    cells = [
        _Cell(lang, _result(flat[name], entry) if name in flat else None)
        for lang, flat in per_language.items()
    ]
    sentence = str(entry.sentence) if entry.sentence is not None else None
    return _MetricRow(str(entry.label), sentence, cells)


def _result(stored: dict[str, Any], entry: MetricEntry) -> _Result:
    value, target, passed = stored.get("value"), stored.get("target"), stored.get("passed")
    bound = _bound(entry)
    verdict, verdict_text = _verdict(passed) if isinstance(passed, bool) else ("", "")
    return _Result(
        value=_("not measured") if value is None else _figure(value, entry),
        bound=bound,
        target=None if target is None else _figure(target, entry),
        verdict=verdict,
        verdict_text=verdict_text,
        n=_n(stored.get("n")),
    )


def _bound(entry: MetricEntry) -> str:
    """`≥` or `≤` before a target; nothing for a metric outside the catalog."""
    return "" if entry.unit is None else "≤" if entry.at_most else "≥"


def _n(n: Any) -> str | None:
    """The stored number of cases: a number grouped (`40.0` as `40`), anything else as stored."""
    if n is None:
        return None
    if isinstance(n, int | float) and not isinstance(n, bool):
        return format.count(n)
    return str(n)


def _figure(value: Any, entry: MetricEntry) -> str:
    """A stored figure by its unit (a share as a percentage, a count as a number, a time in ms); a metric
    outside the catalog, or a figure that isn't a number, as stored."""
    if entry.unit is None or not isinstance(value, int | float):
        return str(value)
    return _formatter(entry.unit)(value)


def _formatter(unit: str) -> Callable[[float], str]:
    return {SHARE: _share, COUNT: format.count, MS: _ms}[unit]


def _share(value: float) -> str:
    return str(format.percent(value))


def _ms(value: float) -> str:
    return format.milliseconds(format.whole_ms(Decimal(repr(value))))


def _trend_query() -> QuerySet[EvalRun]:
    """Every stored `pre_release` run in creation order (ties by id), each annotated `live`."""
    went_live = CorpusVersion.objects.filter(eval_run=OuterRef("pk"), status__in=WENT_LIVE)
    return (
        EvalRun.objects.filter(run_kind=PRE_RELEASE)
        .annotate(live=Exists(went_live))
        .only("created_at", "corpus_version", "model_config_version", "metrics", "passed")
        .order_by("created_at", "id")
    )


def _mark(run: EvalRun) -> str:
    """A run's point on the charts: live first, then blocked, plain otherwise."""
    if run.live:  # type: ignore[attr-defined]  # annotated by `_trend_query`
        return LIVE_CLASS
    return PLAIN_CLASS if run.passed else BLOCKED_CLASS


def _trend_runs(runs: Sequence[EvalRun]) -> list[_TrendRun]:
    return [
        _TrendRun(
            number=number,
            created_at=run.created_at,
            corpus_version=run.corpus_version,
            models=run.model_config_version[:SHORT_HASH],
            live=run.live,  # type: ignore[attr-defined]
            blocked=not run.passed,
        )
        for number, run in enumerate(runs, start=1)
    ]


def _trend_languages(run: EvalRun) -> list[dict[str, dict[str, Any]]]:
    """A run's metrics flattened (`_flatten`), one mapping per trend language."""
    metrics = run.metrics if isinstance(run.metrics, dict) else {}
    stored = metrics.get("languages")
    languages = stored if isinstance(stored, dict) else {}
    return [_flatten(languages.get(lang)) for lang in TREND_LANGUAGES]


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, int | float) and not isinstance(value, bool) else None


def _trend(runs: Sequence[EvalRun]) -> list[_TrendChart]:
    """One chart per gated metric, a metric with a stored target in any run, in the catalog's order, unknown
    names after it in the order they were stored."""
    flat = [_trend_languages(run) for run in runs]
    gated = list(
        dict.fromkeys(
            name
            for languages in flat
            for metrics in languages
            for name, stored in metrics.items()
            if stored.get("target") is not None
        )
    )
    ordered = [name for name in METRICS if name in gated] + [name for name in gated if name not in METRICS]
    marks = [_mark(run) for run in runs]
    return [_trend_chart(name, flat, marks) for name in ordered]


def _trend_chart(name: str, flat: list[list[dict[str, dict[str, Any]]]], marks: list[str]) -> _TrendChart:
    entry = METRICS.get(name) or unknown_metric(name)
    stored = [[metrics.get(name, {}) for metrics in languages] for languages in flat]  # per run, per language
    target = next(
        (found["target"] for run in reversed(stored) for found in run if found.get("target") is not None),
        None,
    )
    values = [[_number(found.get("value")) for found in run] for run in stored]
    if entry.unit == SHARE:
        top = SHARE_TOP
    else:
        figures = [value for run in values for value in run if value is not None]
        top = max(MIN_COUNT_TOP, charts.nice_max(max([*figures, _number(target) or 0], default=0)))
    lines = []
    for index, lang in enumerate(TREND_LANGUAGES):
        points = charts.line_points([run[index] for run in values], top)
        lines.append(
            _TrendLine(
                lang,
                charts.polyline_segments(points),
                [
                    _TrendMark(
                        point.x, point.y, mark, charts.cross_path(point) if mark == BLOCKED_CLASS else None
                    )
                    for point, mark in zip(points, marks, strict=True)
                    if point is not None
                ],
            )
        )
    target_value = _number(target)
    numbered = charts.line_numbered(len(stored))
    return _TrendChart(
        label=str(entry.label),
        bound=_bound(entry),
        target=None if target is None else _figure(target, entry),
        target_y=None if target_value is None else charts.line_y(target_value, top),
        lines=lines,
        gridlines=[charts.line_y(tick, top) for tick in charts.ticks(top)],
        axis=[
            (charts.line_y(top, top), _axis_label(top, entry)),
            (charts.line_y(0, top), _axis_label(0, entry)),
        ],
        numbers=[
            (charts.line_x(index, len(stored)), index + 1) for index, shown in enumerate(numbered) if shown
        ],
        figures=[
            _TrendFigure(
                number,
                [
                    _("not measured") if found.get("value") is None else _figure(found["value"], entry)
                    for found in run
                ],
            )
            for number, run in enumerate(stored, start=1)
        ],
    )


def _axis_label(value: float, entry: MetricEntry) -> str:
    """A y axis label by the metric's unit; a metric outside the catalog reads as a count."""
    return format.count(value) if entry.unit is None else _formatter(entry.unit)(value)
