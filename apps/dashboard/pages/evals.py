"""The evals page, `/dash/evals` (LLD "Dashboard pages", "Evals figures"): the current pre-release run of the
active version, each metric per layer and language as `eval_runs.metrics` stores it, its failures, the results
that flipped against the previous version's run, and the datasets.

Values, targets, verdicts and `n` are shown, never recomputed (F03-T01, "Decisions"): only their formatting is
the page's. A career fact's expected and answer, and a question meant to stay off the public pages, never
reach the template (F03-T02, "Decisions").
"""

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from data.models import CorpusVersion, EvalResult, EvalRun
from django.db.models import Count, Exists, OuterRef, Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import translation
from django.utils.translation import gettext as _

from pages import format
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
WENT_LIVE = ("active", "retired")  # the statuses of a version a run let go live (LLD "6.1 Corpus version")
SHORT_HASH = 12  # hex digits of `model_config_version` shown, as the eval set version is shortened
PASS_CLASS, FAIL_CLASS = "is-pass", "is-fail"
METRIC_FIELDS = ("value", "target", "passed", "n")  # what a stored metric holds (LLD "6.12 Eval run")
# A case's rows in this order (`eval_results.layer`).
RESULT_LAYERS = ("retrieval", "generation", "end_to_end")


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
class _Question:
    """A row's question as the page may show it."""

    text: str | None  # None: hidden, or stored before the question column
    hidden: bool  # the case expects its question off the public pages: the trace page's placeholder
    case_id: str  # shown in place of a question stored before the column


@dataclass(frozen=True)
class _Texts:
    """A row's expected and given answer; both None for a career fact, which never shows them."""

    career_fact: bool
    expected: str | None
    answer: str | None


@dataclass(frozen=True)
class _Failure:
    question: _Question
    layer: str
    reason: str | None
    texts: _Texts


@dataclass(frozen=True)
class _FailureGroup:
    dataset: str
    rows: list[_Failure]


@dataclass(frozen=True)
class _Side:
    """One run's result of a flipped case: its verdict, reason and answer (None for a career fact)."""

    verdict: str
    verdict_text: str
    reason: str | None
    answer: str | None


@dataclass(frozen=True)
class _Flip:
    dataset: str
    question: _Question
    layer: str
    expected: str | None  # the current row's; None for a career fact
    career_fact: bool
    previous: _Side
    current: _Side


def evals_page(request: HttpRequest) -> HttpResponse:
    lang = page_language(request)
    with translation.override(lang):
        run, linked = current_run()
        context: dict[str, Any] = {
            "active_tab": "evals",
            "run": run,
            "linked": linked,
            "datasets": _datasets(run),
            "failures": _failures(run) if run is not None else [],
        }
        if run is not None:
            previous = previous_run(run)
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
                previous=previous,
                flipped=_flipped(run, previous) if previous is not None else [],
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
    datasets = list(DATASETS)
    dataset = datasets.index(result.dataset) if result.dataset in datasets else len(datasets)
    layer = RESULT_LAYERS.index(result.layer) if result.layer in RESULT_LAYERS else len(RESULT_LAYERS)
    return dataset, result.dataset, result.question_id, layer


def _question(results: list[EvalResult]) -> _Question:
    """The first stored question of `results` (one case's rows), as the page may show it: hidden when any of
    them expects its question off the public pages."""
    hidden = any(result.public_ok_expected is False for result in results)
    stored = next((result.question for result in results if result.question is not None), None)
    return _Question(None if hidden else stored, hidden, results[0].question_id)


def _texts(result: EvalResult) -> _Texts:
    if result.career_fact:
        return _Texts(True, None, None)
    return _Texts(False, result.expected, result.answer)


def _layer_title(layer: str) -> str:
    return str(LAYERS[layer]) if layer in LAYERS else layer


def _failures(run: EvalRun) -> list[_FailureGroup]:
    """Each failed row of `run`, failed measurements included, grouped by dataset."""
    failed = sorted(EvalResult.objects.filter(eval_run=run, passed=False), key=_case_order)
    groups: dict[str, list[_Failure]] = {}
    for result in failed:
        failure = _Failure(_question([result]), _layer_title(result.layer), result.reason, _texts(result))
        groups.setdefault(result.dataset, []).append(failure)
    return [_FailureGroup(dataset, rows) for dataset, rows in groups.items()]


def _verdict(passed: bool) -> tuple[str, str]:
    return (PASS_CLASS, _("pass")) if passed else (FAIL_CLASS, _("fail"))


def _side(result: EvalResult, career_fact: bool) -> _Side:
    verdict, verdict_text = _verdict(result.passed)
    return _Side(verdict, verdict_text, result.reason, None if career_fact else result.answer)


def _case_key(result: EvalResult) -> tuple[str, str, str]:
    """What matches a row across runs: its dataset, case id and layer."""
    return result.dataset, result.question_id, result.layer


def _flipped(current: EvalRun, previous: EvalRun) -> list[_Flip]:
    """Each (dataset, case id, layer) whose verdict differs between the two runs; a case in only one isn't."""
    before = {_case_key(r): r for r in EvalResult.objects.filter(eval_run=previous)}
    flips: list[_Flip] = []
    for now in sorted(EvalResult.objects.filter(eval_run=current), key=_case_order):
        then = before.get(_case_key(now))
        if then is None or then.passed == now.passed:
            continue
        career_fact = now.career_fact or then.career_fact
        flips.append(
            _Flip(
                dataset=now.dataset,
                question=_question([now, then]),
                layer=_layer_title(now.layer),
                expected=None if career_fact else now.expected,
                career_fact=career_fact,
                previous=_side(then, career_fact),
                current=_side(now, career_fact),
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
    bound = "" if entry.unit is None else "≤" if entry.at_most else "≥"
    if passed is True:
        verdict, verdict_text = PASS_CLASS, _("pass")
    elif passed is False:
        verdict, verdict_text = FAIL_CLASS, _("fail")
    else:
        verdict, verdict_text = "", ""
    return _Result(
        value=_("not measured") if value is None else _figure(value, entry),
        bound=bound,
        target=None if target is None else _figure(target, entry),
        verdict=verdict,
        verdict_text=verdict_text,
        n=_n(stored.get("n")),
    )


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
