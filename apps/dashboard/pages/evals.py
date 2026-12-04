"""The evals page, `/dash/evals` (LLD "Dashboard pages", "Evals figures"): the current pre-release run of the
active version, each metric per layer and language as `eval_runs.metrics` stores it, and the datasets.

Values, targets, verdicts and `n` are shown, never recomputed (F03-T01, "Decisions"): only their formatting is
the page's.
"""

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from data.models import CorpusVersion, EvalResult, EvalRun
from django.db.models import Count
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
SHORT_HASH = 12  # hex digits of `model_config_version` shown, as the eval set version is shortened
PASS_CLASS, FAIL_CLASS = "is-pass", "is-fail"
METRIC_FIELDS = ("value", "target", "passed", "n")  # what a stored metric holds (LLD "6.12 Eval run")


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
    """The previous version's run (F03-T02 and T05 read it): the newest stored `pre_release` run created
    before `current` with another corpus version or `model_config_version`."""
    return (
        EvalRun.objects.filter(run_kind=PRE_RELEASE, created_at__lt=current.created_at)
        .exclude(corpus_version=current.corpus_version, model_config_version=current.model_config_version)
        .order_by("-created_at", "-id")
        .first()
    )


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
