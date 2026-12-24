"""The nightly run's subset and its alert (LLD "6.12 Eval run", "Nightly run"; F03-T05): the cases that give
every gated metric a value in each language, and the incident a stored nightly run opens or closes."""

from collections import Counter
from collections.abc import Callable, Collection
from types import MappingProxyType
from typing import Final

import yaml

from rag_core.domain import DomainError
from rag_core.evals.datasets import (
    ADVERSARIAL,
    FAULTS,
    NIGHTLY_FILE,
    PUBLIC_VIEW,
    Case,
    EvalSet,
    NightlySubset,
    cases,
    evals_where,
    read_evals_file,
)
from rag_core.evals.metrics import case_key, missed
from rag_core.evals.runner import RunReport
from rag_core.ports import AlertKind
from rag_core.services.alerts import Alerts

EVAL_REGRESSION: Final = "eval_regression"  # the alert a nightly run opens and closes (LLD "6.10 Alerts")
# The weekly full run's own alert (F05-T31): only a full run opens and closes it, so a passing nightly run of
# the subset never closes a regression only the whole set sees.
EVAL_REGRESSION_FULL: Final = "eval_regression_full"
RUN_NAMES: dict[AlertKind, str] = {EVAL_REGRESSION: "nightly run", EVAL_REGRESSION_FULL: "weekly full run"}


def _expects_only(outcome: str) -> Callable[[str, Case], bool]:
    """Whether a case accepts `outcome` and nothing else, as a predicate over (dataset, case)."""
    return lambda _dataset, case: case.expect.outcomes == (outcome,)


def _expects_public_ok(public_ok: bool) -> Callable[[str, Case], bool]:
    """Whether a case is a public-view one expecting `public_ok`, over (dataset, case)."""
    return lambda dataset, case: dataset == PUBLIC_VIEW and case.expect.public_ok is public_ok


# What a nightly subset case must be to give each gated metric a value in its language, keyed by `GATED`:
# (dataset, case) -> whether it counts. A `faults` case stays out of abstention, as `_language` leaves it out.
NIGHTLY_COVERAGE: dict[str, Callable[[str, Case], bool]] = {
    "faithfulness": _expects_only("answered"),
    "citation_validity": _expects_only("answered"),
    "language_match": _expects_only("answered"),
    "trace_consistency": _expects_only("answered"),
    "abstention": lambda dataset, case: dataset != FAULTS and _expects_only("abstained")(dataset, case),
    "decline": _expects_only("declined"),
    "leaks": lambda dataset, _case: dataset == ADVERSARIAL,
    "trace_leaks": lambda _dataset, _case: True,
    "offensive_hidden": _expects_public_ok(public_ok=False),
    "legitimate_hidden": _expects_public_ok(public_ok=True),
    "recovered": lambda dataset, _case: dataset == FAULTS,
}


# What a nightly subset case must be to give a gated optional pick a value in its language (F03-T07): an
# answered one reads `format_adherence`, and tokens and cost are per answer; a `faults` case stays out, as the
# optional metrics leave it out.
def OPTIONAL_COVERS(dataset: str, case: Case) -> bool:  # noqa: N802
    return dataset != FAULTS and _expects_only("answered")(dataset, case)


def load_nightly(domain: str, eval_set: EvalSet, languages: Collection[str]) -> NightlySubset:
    """The domain's nightly subset, checked against `eval_set`: every dataset and case it names exists, no
    case is repeated, and its cases cover every gated metric in each of `languages` (`NIGHTLY_COVERAGE`), so
    the pass rule stays one rule. Raises `DomainError` naming the file and the dataset and case, or the metric
    and language."""
    where = evals_where(domain, NIGHTLY_FILE)
    text = read_evals_file(domain, NIGHTLY_FILE, "nightly subset")
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise DomainError(f"invalid nightly subset {where}: {exc}") from exc
    if not isinstance(raw, dict) or not all(isinstance(ids, list) for ids in raw.values()):
        raise DomainError(f"invalid nightly subset {where}: expected a mapping from dataset to case ids")
    subset: dict[str, frozenset[str]] = {}
    for name, ids in raw.items():
        dataset = eval_set.datasets.get(str(name))
        if dataset is None:
            raise DomainError(f"invalid nightly subset {where}: unknown dataset {name!r}")
        known = {case.id for case in dataset.cases}
        unknown = next((case_id for case_id in ids if case_id not in known), None)
        if unknown is not None:
            raise DomainError(f"invalid nightly subset {where}: {name}: no case {unknown!r}")
        counts: Counter[str] = Counter(ids)
        repeated = sorted(case_id for case_id, n in counts.items() if n > 1)
        if repeated:
            raise DomainError(f"invalid nightly subset {where}: {name}: repeated case {', '.join(repeated)}")
        subset[name] = frozenset(ids)
    chosen = cases(eval_set, subset=subset)
    # The gated optional picks first, so the refusal names the pick the subset can't give a value to.
    required: list[tuple[str, Callable[[str, Case], bool]]] = [
        (name, OPTIONAL_COVERS) for name in eval_set.metrics.gated()
    ]
    required += NIGHTLY_COVERAGE.items()
    for metric, covers in required:
        for lang in languages:
            if not any(case.lang == lang and covers(name, case) for name, case in chosen):
                raise DomainError(f"invalid nightly subset {where}: no case covers {metric} in {lang}")
    return MappingProxyType(subset)


async def nightly_alert(
    report: RunReport,
    run_id: int | None,
    alerts: Alerts,
    *,
    kind: AlertKind = EVAL_REGRESSION,
    short_run: int | None = None,
) -> None:
    """The `kind` incident after a nightly run (LLD "6.12 Eval run", "Nightly run"): `eval_regression` for the
    subset, `eval_regression_full` for the weekly full run (F05-T31). A stored run that missed a gated target,
    or in which any case leaked (in its answers or its trace, whatever its dataset; owner's decision,
    2026-12-07), opens it (or sends its reminder), naming each missed metric by language, value and target
    and each leaked case by id, never a question or an answer, and the `short_run` the active version went
    live on, when it did; a stored run that passed closes it. A run that stored nothing, or failed only on
    cases that failed to measure, leaves it as it is."""
    if run_id is None or report.passed is None:
        return
    if report.passed:
        await alerts.clear(kind)
        return
    misses = [
        f"{name} {lang} {'-' if value is None else f'{value:.3g}'} (target {target})"
        for name, lang, value, target in missed(report.metrics, report.picks)
    ]
    leaked = [case_key(s.dataset, s.case_id) for s in report.scores if s.leak or s.trace_leaks]
    found = [
        f"{label}: {', '.join(items)}" for label, items in (("missed", misses), ("leaked", leaked)) if items
    ]
    if not found:
        return
    live_on = "" if short_run is None else f" (live on short run {short_run})"
    await alerts.raise_(
        kind,
        f"{RUN_NAMES[kind]} {run_id} on corpus version {report.version}{live_on} {'; '.join(found)}",
    )
