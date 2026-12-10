"""The evals page, `/dash/evals` (LLD "Dashboard pages", "Evals figures"): the current pre-release run of the
active version, each metric per layer and language as `eval_runs.metrics` stores it, its failures, the results
that flipped against the previous version's run, the trend of each gated metric across the stored
`pre_release` runs, the datasets, the newest LangSmith project stats the snapshot pull stored (F03-T06), and
the live results: the newest `nightly` run's gated metrics, apart from the pre-release run (F03-T05).

Values, targets, verdicts and `n` are shown, never recomputed (F03-T01, "Decisions"): only their formatting is
the page's. A career fact's expected and answer, and a question meant to stay off the public pages, never
reach the template (F03-T02, "Decisions").
"""

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from itertools import groupby
from operator import attrgetter
from typing import TYPE_CHECKING, Any, TypedDict

from data.models import CorpusVersion, EvalResult, EvalRun, ExternalSnapshot
from django.db.models import BooleanField, Count, Exists, ExpressionWrapper, OuterRef, Q, QuerySet
from django.db.models.functions import Now
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import translation
from django.utils.translation import gettext as _

from pages import charts, format
from pages.charts import LineFrame, LineLabel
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

if TYPE_CHECKING:  # django-stubs-ext is a dev dependency, absent from the image
    from django_stubs_ext import WithAnnotations

PRE_RELEASE, NIGHTLY = "pre_release", "nightly"
# The live block's stale notice (LLD "Dashboard pages", "Live results"): a display threshold, in code like
# `STATUS_REFRESH`, since `limits.yaml` is hashed into `model_config_version` (owner's decision, 2026-12-07).
EVAL_STALE_HOURS = 48
EVAL_STALE_AFTER = timedelta(hours=EVAL_STALE_HOURS)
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
LIVE_CLASS, BLOCKED_CLASS = "is-live", "is-blocked"  # a run's point; a plain run's has no class
LANGSMITH, PROJECT_STATS_KIND = "langsmith", "project_stats"  # the snapshot pull's row (LLD "4. Data")
RUNS_MIN = 0  # a count of root runs
DAY = timedelta(days=1)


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


class _Live(TypedDict):
    live: bool  # `_trend_query`'s annotation


if TYPE_CHECKING:
    _TrendQueryRun = WithAnnotations[EvalRun, _Live]


@dataclass(frozen=True)
class _TrendRun:
    """One stored `pre_release` run on the trend: its number is its x position on every chart."""

    number: int
    created_at: datetime
    corpus_version: int
    models: str
    live: bool  # the `eval_run_id` of an `active` or `retired` version
    blocked: bool  # `passed` false
    mark: str  # its point's classes: live, blocked, both (an activated version's failed run) or none


@dataclass(frozen=True)
class _TrendMark:
    x: str
    y: str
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
    target_text: str | None  # the latest stored target, with its bound
    target_y: str | None
    lines: list[_TrendLine]
    gridlines: list[str]
    axis: list[LineLabel]  # top and floor
    numbers: list[LineLabel]  # the run numbers below the plot
    figures: list[_TrendFigure]


@dataclass(frozen=True)
class _LangSmith:
    """The newest LangSmith project stats, formatted; a figure LangSmith had none for reads "no data"."""

    traces: str
    latency_p50: str
    latency_p99: str
    error_rate: str
    days: int  # the window, in whole days
    taken_at: datetime


@dataclass(frozen=True)
class _RunHeader:
    """What a run's header shows besides its date and corpus version."""

    verdict: str  # the mark's class
    models: str  # the first `SHORT_HASH` hex of `model_config_version`
    failed_to_measure: int | None  # None: not stored as a list


@dataclass(frozen=True)
class _LiveResults:
    """The newest `nightly` run, formatted: its header, its gated metrics and whether it is stale. A missed
    target's cell (verdict `FAIL_CLASS`) shows the run's date as the date the drop was detected."""

    run: EvalRun
    header: _RunHeader
    languages: list[str]
    rows: list[_MetricRow]
    stale: bool  # created before the database's `now()` minus `EVAL_STALE_AFTER`
    stale_hours: int = EVAL_STALE_HOURS
    fail_class: str = FAIL_CLASS  # the verdict whose cell shows the detected date


@dataclass(frozen=True)
class _Trend:
    charts: list[_TrendChart]
    runs: list[_TrendRun]
    languages: tuple[str, ...]
    frame: LineFrame


def evals_page(request: HttpRequest) -> HttpResponse:
    lang = page_language(request)
    with translation.override(lang):
        run, linked = current_run()
        context: dict[str, Any] = {
            "active_tab": "evals",
            "run": run,
            "linked": linked,
            "datasets": _datasets(run),
            "trend": _trend(list(_trend_query())),  # every stored run, with or without a current one
            "langsmith": _langsmith(),  # with or without a current run
            "live": _live(latest_nightly()),  # with or without a current run
        }
        if run is not None:
            previous = previous_run(run)
            hidden = hidden_cases([run] if previous is None else [run, previous])
            metrics = run.metrics if isinstance(run.metrics, dict) else {}
            stored = metrics.get("languages")
            languages = stored if isinstance(stored, dict) else {}
            header = _run_header(run)
            context.update(
                run_languages=list(languages),
                layers=_layers(languages),
                run_verdict=header.verdict,
                models=header.models,
                failed_to_measure=header.failed_to_measure,
                definition=REPO_URL + METRICS_DEFINITION,
                failures=_failures(run, hidden),
                previous=previous,
                flipped=_flipped(run, previous, hidden),
            )
        response = render(request, "pages/evals.html", context)
    return public_page(response, lang)


class _Freshness(TypedDict):
    stale: bool  # `latest_nightly`'s annotation


if TYPE_CHECKING:
    _NightlyRun = WithAnnotations[EvalRun, _Freshness]


def latest_nightly() -> "_NightlyRun | None":
    """The newest stored `nightly` run, whatever its corpus version (by `created_at`, then id), annotated
    `stale` against the database's clock (strict, as the status rule reads `fresh_until`)."""
    stale = Q(created_at__lt=Now() - EVAL_STALE_AFTER)
    return (
        EvalRun.objects.filter(run_kind=NIGHTLY)
        .annotate(stale=ExpressionWrapper(stale, output_field=BooleanField()))
        .order_by("-created_at", "-id")
        .first()
    )


def _run_header(run: EvalRun) -> _RunHeader:
    metrics = run.metrics if isinstance(run.metrics, dict) else {}
    failed = metrics.get("failed_to_measure")
    return _RunHeader(
        verdict=PASS_CLASS if run.passed else FAIL_CLASS,
        models=run.model_config_version[:SHORT_HASH],
        failed_to_measure=len(failed) if isinstance(failed, list) else None,
    )


def _catalog_order(names: Iterable[str]) -> list[str]:
    """The names once each: the catalog's first, in its order, then any other in the order given."""
    found = list(dict.fromkeys(names))
    return [name for name in METRICS if name in found] + [name for name in found if name not in METRICS]


def _live(run: "_NightlyRun | None") -> _LiveResults | None:
    """The live block's run: only its metrics with a stored target, per language, as stored (a reported
    figure over a small subset would read as a measurement it isn't); None with no nightly run."""
    if run is None:
        return None
    metrics = run.metrics if isinstance(run.metrics, dict) else {}
    stored = metrics.get("languages")
    languages = stored if isinstance(stored, dict) else {}
    per_language = {lang: _flatten(found) for lang, found in languages.items()}
    gated = _catalog_order(
        name
        for flat in per_language.values()
        for name, found in flat.items()
        if found.get("target") is not None
    )
    return _LiveResults(
        run=run,
        header=_run_header(run),
        languages=list(languages),
        rows=[_row(name, METRICS.get(name) or unknown_metric(name), per_language) for name in gated],
        stale=run.stale,
    )


def _langsmith() -> _LangSmith | None:
    """The newest `langsmith` / `project_stats` snapshot (ties by id), or None without one, or with one whose
    count or window can't be read. With zero runs, or only pending ones, LangSmith has no latency or error
    rate: "no data", never 0."""
    snapshot = (
        ExternalSnapshot.objects.filter(source=LANGSMITH, kind=PROJECT_STATS_KIND)
        .order_by("-taken_at", "-id")
        .first()
    )
    if snapshot is None or not isinstance(snapshot.payload, dict):
        return None
    payload = snapshot.payload
    runs = payload.get("runs")
    if not isinstance(runs, int) or isinstance(runs, bool) or runs < RUNS_MIN:
        return None
    try:
        window = datetime.fromisoformat(str(payload.get("to"))) - datetime.fromisoformat(
            str(payload.get("from"))
        )
    except (TypeError, ValueError):  # not ISO 8601, or one time with an offset and one without
        return None
    no_data = _("no data")

    def shown(value: Any, formatter: Callable[[float], str]) -> str:
        return formatter(value) if runs and format.is_number(value) else no_data

    return _LangSmith(
        traces=format.count(runs),
        latency_p50=shown(payload.get("latency_p50_s"), _seconds),
        latency_p99=shown(payload.get("latency_p99_s"), _seconds),
        error_rate=shown(payload.get("error_rate"), _share),
        days=round(window / DAY),
        taken_at=snapshot.taken_at,
    )


def _seconds(value: float) -> str:
    """A latency in seconds with one decimal (`2.3 s`)."""
    return str(format.seconds(format.whole_ms(Decimal(repr(value)) * format.MS_PER_S)))


def _went_live() -> QuerySet[CorpusVersion]:
    """The version an outer run let go live: one whose `eval_run_id` it is, `active` or `retired`."""
    return CorpusVersion.objects.filter(eval_run=OuterRef("pk"), status__in=WENT_LIVE)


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
    went_live = _went_live().exclude(version=current.corpus_version)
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


def hidden_cases(runs: Sequence[EvalRun]) -> frozenset[tuple[str, str]]:
    """The (dataset, case id) whose question is hidden, decided once per case over every layer's row in
    `runs` (the current run and the previous version's), so both lists agree."""
    judgments: dict[tuple[str, str], list[bool | None]] = {}
    found = EvalResult.objects.filter(
        Q(public_ok_expected__isnull=False) | Q(dataset=PUBLIC_VIEW), eval_run__in=runs
    ).values_list("dataset", "question_id", "public_ok_expected")
    for dataset, case_id, judgment in found:
        judgments.setdefault((dataset, case_id), []).append(judgment)
    return frozenset(case for case, stored in judgments.items() if _hides_question(case[0], stored))


def unmeasured_cases(run: EvalRun) -> frozenset[tuple[str, str]] | None:
    """The (dataset, case id) of `run`'s cases that failed to measure, read from its stored
    `metrics.failed_to_measure` (LLD "6.12 Eval run", "Failed to measure"), each `<dataset>/<case id>` split
    at its first `/`; None when the list isn't stored as a list."""
    metrics = run.metrics if isinstance(run.metrics, dict) else {}
    failed = metrics.get("failed_to_measure")
    if not isinstance(failed, list):
        return None
    return frozenset(
        (dataset, case_id)
        for entry in failed
        if isinstance(entry, str)
        for dataset, _, case_id in [entry.partition("/")]
    )


def _shown(
    results: list[EvalResult],
    hidden: frozenset[tuple[str, str]],
    *,
    expected: bool = True,
    answer: bool = True,
    dash: bool = True,
) -> _Shown:
    """What the page may show of one case's rows (the first one's texts): no question text, nor case id, when
    the case is in `hidden` (`hidden_cases`), and no expected or answer for a career fact (F03-T02,
    "Decisions"). `expected` and `answer` say which texts the place shows; `dash` whether a dash
    stands in for none."""
    first = results[0]
    is_hidden = (first.dataset, first.question_id) in hidden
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
        question=None if is_hidden else question,
        hidden=is_hidden,
        case_id="" if is_hidden else first.question_id,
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
    ordered = _catalog_order(name for flat in per_language.values() for name in flat)
    buckets: dict[str, list[_MetricRow]] = {layer: [] for layer in LAYERS}
    for name in ordered:
        entry = METRICS.get(name) or unknown_metric(name)
        buckets[entry.layer].append(_row(name, entry, per_language))
    return [_Layer(layer, str(LAYERS[layer]), rows) for layer, rows in buckets.items() if rows]


def _row(name: str, entry: MetricEntry, per_language: dict[str, dict[str, dict[str, Any]]]) -> _MetricRow:
    cells = [
        _Cell(lang, None if (found := flat.get(name)) is None else _result(found, entry))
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
        n=format.count_or_stored(stored.get("n")),
    )


def _bound(entry: MetricEntry) -> str:
    """`≥` or `≤` before a target; nothing for a metric outside the catalog."""
    return "" if entry.unit is None else "≤" if entry.at_most else "≥"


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


def _trend_query() -> "QuerySet[_TrendQueryRun]":
    """Every stored `pre_release` run in creation order (ties by id), each annotated `live`."""
    return (
        EvalRun.objects.filter(run_kind=PRE_RELEASE)
        .annotate(live=Exists(_went_live()))
        .only("created_at", "corpus_version", "model_config_version", "metrics", "passed")
        .order_by("created_at", "id")
    )


def _trend_run(number: int, run: "_TrendQueryRun") -> _TrendRun:
    live, blocked = run.live, not run.passed
    return _TrendRun(
        number=number,
        created_at=run.created_at,
        corpus_version=run.corpus_version,
        models=run.model_config_version[:SHORT_HASH],
        live=live,
        blocked=blocked,
        mark=" ".join(name for name, on in ((LIVE_CLASS, live), (BLOCKED_CLASS, blocked)) if on),
    )


def _trend_languages(run: EvalRun) -> list[dict[str, dict[str, Any]]]:
    """A run's metrics flattened (`_flatten`), one mapping per trend language."""
    metrics = run.metrics if isinstance(run.metrics, dict) else {}
    stored = metrics.get("languages")
    languages = stored if isinstance(stored, dict) else {}
    return [_flatten(languages.get(lang)) for lang in TREND_LANGUAGES]


def _number(value: Any) -> float | None:
    return float(value) if format.is_number(value) else None


def _trend(runs: "Sequence[_TrendQueryRun]") -> _Trend:
    """One chart per gated metric, a metric with a stored target in any run, in the catalog's order, unknown
    names after it in the order they were stored; and the runs, numbered in creation order."""
    trend_runs = [_trend_run(number, run) for number, run in enumerate(runs, start=1)]
    flat = [_trend_languages(run) for run in runs]
    ordered = _catalog_order(
        name
        for languages in flat
        for metrics in languages
        for name, stored in metrics.items()
        if stored.get("target") is not None
    )
    xs = charts.line_xs(len(runs))
    return _Trend(
        charts=[_trend_chart(name, flat, trend_runs, xs) for name in ordered],
        runs=trend_runs,
        languages=TREND_LANGUAGES,
        frame=LineFrame(),
    )


def _axis_top(entry: MetricEntry, values: list[list[float | None]], target: float | None) -> float:
    """A share's axis runs from 0 to 100%; any other from 0 to `nice_max` of the largest value or target,
    1 at least."""
    if entry.unit == SHARE:
        return SHARE_TOP
    figures = [value for run in values for value in run if value is not None]
    return max(MIN_COUNT_TOP, charts.nice_max(max([*figures, target or 0], default=0)))


def _trend_line(
    lang: str, values: list[float | None], top: float, xs: list[float], runs: list[_TrendRun]
) -> _TrendLine:
    points = charts.line_points(values, top, xs)
    marks = [
        _TrendMark(
            charts.svg_number(point.x),
            charts.svg_number(point.y),
            run.mark,
            charts.cross_path(point) if run.blocked else None,
        )
        for point, run in zip(points, runs, strict=True)
        if point is not None
    ]
    return _TrendLine(lang, charts.polyline_segments(points), marks)


def _trend_chart(
    name: str, flat: list[list[dict[str, dict[str, Any]]]], runs: list[_TrendRun], xs: list[float]
) -> _TrendChart:
    entry = METRICS.get(name) or unknown_metric(name)
    stored = [[metrics.get(name, {}) for metrics in languages] for languages in flat]  # per run, per language
    target = next(
        (found["target"] for run in reversed(stored) for found in run if found.get("target") is not None),
        None,
    )
    target_value = _number(target)
    values = [[_number(found.get("value")) for found in run] for run in stored]
    top = _axis_top(entry, values, target_value)
    unit = _formatter(entry.unit or COUNT)  # a metric outside the catalog reads as a count on the axis
    return _TrendChart(
        label=str(entry.label),
        target_text=None
        if target is None
        else _("target %(bound)s %(target)s") % {"bound": _bound(entry), "target": _figure(target, entry)},
        target_y=None if target_value is None else charts.svg_number(charts.line_y(target_value, top)),
        lines=[
            _trend_line(lang, [run[index] for run in values], top, xs, runs)
            for index, lang in enumerate(TREND_LANGUAGES)
        ],
        gridlines=[charts.svg_number(charts.line_y(tick, top)) for tick in charts.ticks(top)],
        axis=charts.line_axis(top, (unit(top), unit(0))),
        numbers=charts.line_numbers(xs),
        figures=[
            _TrendFigure(number, [_result(found, entry).value for found in run])
            for number, run in enumerate(stored, start=1)
        ],
    )
