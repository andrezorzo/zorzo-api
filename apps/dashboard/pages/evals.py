"""The evals page, `/dash/evals` (LLD "Dashboard pages", "Evals figures"): the current pre-release run of the
active version, each metric per layer and language as `eval_runs.metrics` stores it, and the datasets.

Values, targets, verdicts and `n` are shown, never recomputed (F03-T01, "Decisions"): only their formatting is
the page's.
"""

import re
from dataclasses import dataclass
from datetime import UTC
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
    DEFAULT_DOMAIN,
    LAYERS,
    METRICS,
    METRICS_DEFINITION,
    MS,
    OTHER_LAYER,
    REPO_URL,
    SHARE,
    MetricEntry,
)
from pages.http import public_page
from pages.language import page_language

PRE_RELEASE = "pre_release"
RUN_DATE_FORMAT = "%Y-%m-%d %H:%M"
SHORT_HASH = 12  # hex digits of `model_config_version` shown, as the eval set version is shortened
DOMAIN_NAME = re.compile(
    r"[a-z0-9_]+"
)  # what a domain folder can be called, so a link stays in the repository
NESTED = "."  # a metric nested in the stored JSON (`cross_lingual.recall`)


@dataclass(frozen=True)
class _Result:
    """One metric in one language, as the run stored it, formatted."""

    value: str
    target: str | None  # None: reported, with no target
    passed: bool | None
    n: int


@dataclass(frozen=True)
class _Cell:
    lang: str
    result: _Result | None  # None when the run has no such metric in that language


@dataclass(frozen=True)
class _MetricRow:
    name: str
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
            languages = list(run.metrics.get("languages") or {})
            context.update(
                run_languages=languages,
                layers=_layers(run.metrics, languages),
                run_date=run.created_at.astimezone(UTC).strftime(RUN_DATE_FORMAT),
                models=run.model_config_version[:SHORT_HASH],
                failed_to_measure=len(run.metrics.get("failed_to_measure") or []),
                definition=REPO_URL + METRICS_DEFINITION,
            )
        response = render(request, "pages/evals.html", context)
    return public_page(response, lang)


def current_run() -> tuple[EvalRun | None, bool]:
    """The active version's linked run (the one it was released with) and True; without one (a local
    activation), its newest stored `pre_release` run and False; with no active version, or no run, None."""
    active = CorpusVersion.objects.filter(status="active").first()
    if active is None:
        return None, False
    if active.eval_run_id is not None:
        linked = EvalRun.objects.filter(pk=active.eval_run_id).first()
        if linked is not None:
            return linked, True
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
    and its file in the public repository, under the domain the run's eval set names."""
    domain, cases = DEFAULT_DOMAIN, {}
    if run is not None:
        named = run.dataset.partition("@")[0]
        domain = named if DOMAIN_NAME.fullmatch(named) else DEFAULT_DOMAIN
        counted = (
            EvalResult.objects.filter(eval_run=run)
            .values("dataset")
            .annotate(cases=Count("question_id", distinct=True))
        )
        cases = {row["dataset"]: row["cases"] for row in counted}
    folder = f"{REPO_URL}domains/{domain}/src/domain_{domain}/evals/"
    return [
        _Dataset(name, str(description), cases.get(name), f"{folder}{name}.yaml")
        for name, description in DATASETS.items()
    ]


def _flatten(stored: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """One language's metrics by name, a nested group's (`cross_lingual`) as `<group>.<metric>`."""
    flat: dict[str, dict[str, Any]] = {}
    for name, found in stored.items():
        if not isinstance(found, dict):
            continue
        if found and all(isinstance(inner, dict) for inner in found.values()):
            for inner_name, inner in found.items():
                flat[f"{name}{NESTED}{inner_name}"] = inner
        else:
            flat[name] = found
    return flat


def _layers(metrics: dict[str, Any], languages: list[str]) -> list[_Layer]:
    per_language = {lang: _flatten(metrics["languages"][lang] or {}) for lang in languages}
    stored = list(dict.fromkeys(name for flat in per_language.values() for name in flat))
    known = [name for name in METRICS if name in stored]
    unknown = [name for name in stored if name not in METRICS]
    titles = {
        "retrieval": _("Retrieval"),
        "generation": _("Generation"),
        "end_to_end": _("End to end"),
        OTHER_LAYER: _("Other"),
    }
    layers = []
    for layer in (*LAYERS, OTHER_LAYER):
        names = unknown if layer == OTHER_LAYER else [n for n in known if METRICS[n].layer == layer]
        rows = [_row(name, METRICS.get(name), per_language) for name in names]
        if rows:
            layers.append(_Layer(layer, titles[layer], rows))
    return layers


def _row(
    name: str, entry: MetricEntry | None, per_language: dict[str, dict[str, dict[str, Any]]]
) -> _MetricRow:
    cells = [
        _Cell(lang, _result(flat[name], entry) if name in flat else None)
        for lang, flat in per_language.items()
    ]
    if entry is None:
        return _MetricRow(name, name, None, cells)
    return _MetricRow(name, str(entry.label), str(entry.sentence), cells)


def _result(stored: dict[str, Any], entry: MetricEntry | None) -> _Result:
    value, target = stored.get("value"), stored.get("target")
    passed = stored.get("passed")
    shown_target = None
    if target is not None:
        bound = "≤" if entry is not None and entry.at_most else "≥"
        shown_target = f"{bound} {_figure(target, entry)}" if entry is not None else str(target)
    return _Result(
        value=_("not measured") if value is None else _figure(value, entry),
        target=shown_target,
        passed=passed if isinstance(passed, bool) else None,
        n=int(stored.get("n") or 0),
    )


def _figure(value: Any, entry: MetricEntry | None) -> str:
    """A stored figure by its unit: a share as a percentage, a count as a number, a time in ms; a metric
    outside the catalog as stored."""
    if entry is None or not isinstance(value, int | float):
        return str(value)
    if entry.unit == SHARE:
        return str(format.percent(value))
    if entry.unit == COUNT:
        return format.count(value)
    if entry.unit == MS:
        return format.milliseconds(format.whole_ms(Decimal(repr(value))))
    return str(value)
