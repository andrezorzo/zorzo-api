"""The eval runs the pages read (`/dash/evals`, `/dash/defenses`): the current run, the previous version's
run, the cases whose question is hidden and the cases that failed to measure (LLD "Dashboard pages", "Evals
figures")."""

from collections.abc import Sequence
from typing import Any

from data.models import CorpusVersion, CorpusVersionQuerySet, EvalResult, EvalRun
from django.db.models import Exists, OuterRef, Q

PRE_RELEASE = "pre_release"
PUBLIC_VIEW = "public_view"  # its rows say whether the case's question may appear in public


def went_live() -> CorpusVersionQuerySet:
    """The version an outer run let go live."""
    return CorpusVersion.objects.went_live_with(OuterRef("pk"))


def current_run(runs: Sequence[EvalRun] | None = None) -> tuple[EvalRun | None, bool]:
    """The active version's linked run (the one it was released with) and True; without one (a local
    activation), its newest stored `pre_release` run and False; with no active version, or no run, None.

    `runs`, when given, are every stored `pre_release` run in creation order (ties by id), as the trend reads
    them: the run is picked out of them instead of read again."""
    active = CorpusVersion.objects.filter(status="active").only("version", "eval_run_id").first()
    if active is None:
        return None, False
    if active.eval_run_id is not None:
        found = runs if runs is not None else []
        linked = next((run for run in found if run.pk == active.eval_run_id), None)
        if linked is None:  # a linked run that isn't `pre_release`, or no `runs`
            linked = EvalRun.objects.filter(pk=active.eval_run_id).first()
        if linked is not None:
            return linked, True
    if runs is not None:
        own = [run for run in runs if run.corpus_version == active.version]
        return (own[-1] if own else None), False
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
    another = went_live().exclude(version=current.corpus_version)
    earlier = Q(created_at__lt=current.created_at) | Q(created_at=current.created_at, id__lt=current.pk)
    return (
        EvalRun.objects.filter(earlier, Exists(another), run_kind=PRE_RELEASE)
        .order_by("-created_at", "-id")
        .first()
    )


def _hides_question(dataset: str, judgments: Sequence[bool | None]) -> bool:
    """Whether a case's question is hidden, from the `public_ok_expected` of all its rows: the judged rows
    decide, hidden when any of them expects it off the public pages; with none judged, a `public_view` case
    (rows stored before the question column) is hidden, as its case id describes the content (owner's
    decision, 2026-12-04)."""
    judged = [judgment for judgment in judgments if judgment is not None]
    if judged:
        return False in judged
    return dataset == PUBLIC_VIEW


def hidden_cases(runs: Sequence[EvalRun], dataset: str | None = None) -> frozenset[tuple[str, str]]:
    """The (dataset, case id) whose question is hidden, decided once per case over every layer's row in
    `runs` (the current run and the previous version's), so both lists agree; only `dataset`'s cases when
    given."""
    judgments: dict[tuple[str, str], list[bool | None]] = {}
    found = EvalResult.objects.filter(
        Q(public_ok_expected__isnull=False) | Q(dataset=PUBLIC_VIEW), eval_run__in=runs
    )
    if dataset is not None:
        found = found.filter(dataset=dataset)
    for case_dataset, case_id, judgment in found.values_list("dataset", "question_id", "public_ok_expected"):
        judgments.setdefault((case_dataset, case_id), []).append(judgment)
    return frozenset(case for case, stored in judgments.items() if _hides_question(case[0], stored))


def failed_to_measure_list(run: EvalRun) -> list[Any] | None:
    """The run's stored `metrics.failed_to_measure` (LLD "6.12 Eval run", "Failed to measure"); None when it
    isn't stored as a list."""
    metrics = run.metrics if isinstance(run.metrics, dict) else {}
    failed = metrics.get("failed_to_measure")
    return failed if isinstance(failed, list) else None


def unmeasured_cases(run: EvalRun) -> frozenset[tuple[str, str]] | None:
    """The (dataset, case id) of `run`'s cases that failed to measure, read from its stored
    `metrics.failed_to_measure`, each `<dataset>/<case id>` split at its first `/` (an entry without one,
    which the runner never writes, is left out); None when the list isn't stored as a list."""
    failed = failed_to_measure_list(run)
    if failed is None:
        return None
    return frozenset(
        (dataset, case_id)
        for dataset, case_id in (
            entry.split("/", 1) for entry in failed if isinstance(entry, str) and "/" in entry
        )
    )
