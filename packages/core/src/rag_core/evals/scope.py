"""The scope of a pre-release run sized to the change (LLD "6.12 Eval run", "Short run"; F05-T31): the eval
set's fingerprints, and the one rule that picks a short run or a full one. The eval command calls it to choose
its cases, and a gated activation calls it again, against the version active then, to check a linked short
run (LLD "6.1 Corpus version")."""

import hashlib
import json
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Final, Literal

from rag_core.evals.config import EvalConfig
from rag_core.evals.datasets import EvalSet, NightlySubset, cases
from rag_core.evals.metrics import case_key
from rag_core.ports import CorpusStore, Fingerprints, LinkedRun

__all__ = [
    "SHORT",
    "Baseline",
    "Scope",
    "choose_scope",
    "fingerprints",
    "missing_cases",
    "read_baseline",
]

FINGERPRINT_HEX_CHARS = 12  # of the SHA-256 of a case's or the ruler's canonical JSON
FORCED = "forced by --full"  # the reason of a full run the operator asked for
SHORT: Final = "short"  # a short run's `run_kind` (LLD "6.12 Eval run", "Short run"; F05-T31)

ScopeKind = Literal["short", "full"]


def _digest(value: Any) -> str:
    """The first `FINGERPRINT_HEX_CHARS` hex of the SHA-256 of `value`'s canonical JSON (sorted keys, no
    spaces), so neither a file's formatting nor its key order changes it."""
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()[:FINGERPRINT_HEX_CHARS]


def fingerprints(eval_set: EvalSet, evals: EvalConfig) -> Fingerprints:
    """Each case's fingerprint (every field: id, language, question or turns, fault and expectations), by
    `<dataset>/<case id>`, and the ruler's: the eval judge's prompts as the eval set version reads them, the
    domain's optional metric picks and the eval config's targets, `foreign_language_min` and `unmeasured_max`.
    Run budgets, the judge's timeout and `max_tokens`, and the retry values change no measurement, so they are
    not in the ruler."""
    ruler = {
        "judge_prompts": eval_set.judge_prompts,
        "picks": {name: pick.target for name, pick in eval_set.metrics.picks.items()},
        "targets": evals.targets.model_dump(),
        "foreign_language_min": evals.foreign_language_min,
        "unmeasured_max": evals.unmeasured_max,
    }
    each = {case_key(name, case.id): _digest(case.model_dump(mode="json")) for name, case in cases(eval_set)}
    return Fingerprints(ruler=_digest(ruler), cases=MappingProxyType(each))


@dataclass(frozen=True)
class Baseline:
    """What a candidate is compared with: the active version, its documents (`doc_key` to hash) and its linked
    run (None when it has none)."""

    version: int
    embed_model_tag: str
    documents: Mapping[str, str]
    run: LinkedRun | None


async def read_baseline(store: CorpusStore) -> Baseline | None:
    """The active version, its embedding model, its documents and its linked run; None with no active
    version."""
    version = await store.active_version()
    if version is None:
        return None
    tag = await store.embed_model_tag(version)
    if tag is None:  # deleted between the two reads: as if none were active
        return None
    run = await store.active_linked_run()
    return Baseline(version, tag, await store.document_hashes(version), run)


@dataclass(frozen=True)
class Scope:
    """A sized run's scope: `short`, with its cases, or `full`, with the reasons it is needed."""

    kind: ScopeKind
    reasons: tuple[str, ...]
    changed_documents: tuple[str, ...]
    new_documents: tuple[str, ...]
    changed_cases: tuple[str, ...]  # `<dataset>/<case id>`, in the eval set's order
    cases: NightlySubset | None  # a short run's, each dataset's chosen ids; None for a full run
    case_keys: list[str]  # a short run's cases, `<dataset>/<case id>`, in the eval set's order
    total: int  # the eval set's cases

    def line(self) -> str:
        """The report's scope line (LLD "6.12 Eval run", "Short run", "Report")."""
        if self.kind == "full":
            return f"scope: full ({'; '.join(self.reasons)})"
        changed = ", ".join(self.changed_documents) or "none"
        new = ", ".join(self.new_documents) or "none"
        return (
            f"scope: short ({len(self.case_keys)} of {self.total} cases; documents changed: {changed};"
            f" new: {new}; cases changed: {len(self.changed_cases)})"
        )

    def summary(self) -> dict[str, Any]:
        """The summary line's `scope`."""
        return {
            "kind": self.kind,
            "reasons": list(self.reasons),
            "documents": {"changed": list(self.changed_documents), "new": list(self.new_documents)},
            "cases_changed": list(self.changed_cases),
        }


def forced_full(eval_set: EvalSet) -> Scope:
    """The full run `--full` asks for, whatever the change."""
    return Scope("full", (FORCED,), (), (), (), None, [], len(cases(eval_set)))


def _baseline_reasons(
    baseline: Baseline | None,
    candidate_tag: str,
    current: Fingerprints,
    model_config_version: str,
    judge_model: str,
) -> list[str]:
    """Why the baseline can't size the run: no active version, no linked run or no fingerprints, or a change
    of models config, eval judge, ruler or embedding model since its linked run."""
    if baseline is None:
        return ["no active corpus version"]
    run = baseline.run
    reasons: list[str] = []
    if run is None:
        reasons.append(f"active corpus version {baseline.version} has no linked eval run")
    elif run.fingerprints is None:
        reasons.append(f"the active version's linked run {run.id} has no fingerprints")
    else:
        if run.model_config_version != model_config_version:
            reasons.append("models config changed")
        if run.judge_model != judge_model:
            reasons.append("eval judge changed")
        if run.fingerprints.ruler != current.ruler:
            reasons.append("eval ruler changed")
    if baseline.embed_model_tag != candidate_tag:
        reasons.append("embedding model changed")
    return reasons


def choose_scope(
    candidate_documents: Mapping[str, str],
    candidate_tag: str,
    baseline: Baseline | None,
    eval_set: EvalSet,
    base_set: NightlySubset,
    current: Fingerprints,
    *,
    model_config_version: str,
    judge_model: str,
    max_documents: int,
) -> Scope:
    """The scope of a pre-release run of a candidate (its documents, `doc_key` to hash, and its embedding
    model's tag) against the `baseline` (LLD "6.12 Eval run", "Short run"). A full run is needed, naming each
    reason, with no fingerprinted baseline, another models config, eval judge, ruler or embedding model, a
    document of the active version absent from the candidate (removed or renamed), or more changed and new
    documents than `max_documents`. Otherwise a short run: in the eval set's order, the `base_set`, each case
    whose expected sources name a changed or new document, and each changed case (its fingerprint differs from
    the linked run's, or the linked run has none for it)."""
    reasons = _baseline_reasons(baseline, candidate_tag, current, model_config_version, judge_model)
    # With no active version there is nothing to compare: no document counts as changed or new.
    old = candidate_documents if baseline is None else baseline.documents
    changed = tuple(sorted(k for k, h in candidate_documents.items() if k in old and old[k] != h))
    new = tuple(sorted(k for k in candidate_documents if k not in old))
    removed = sorted(k for k in old if k not in candidate_documents)
    if removed:
        reasons.append(f"documents removed: {', '.join(removed)}")
    if len(changed) + len(new) > max_documents:
        reasons.append(
            f"{len(changed) + len(new)} documents changed or new, more than SHORT_RUN_MAX_DOCUMENTS"
            f" ({max_documents})"
        )
    run = None if baseline is None else baseline.run
    linked = None if run is None or run.fingerprints is None else run.fingerprints.cases
    changed_cases = tuple(
        key for key, value in current.cases.items() if linked is not None and linked.get(key) != value
    )
    total = len(current.cases)
    if reasons:
        return Scope("full", tuple(reasons), changed, new, changed_cases, None, [], total)
    moved = set(changed) | set(new)
    chosen = [
        (name, case)
        for name, case in cases(eval_set)
        if case.id in base_set.get(name, ())
        or moved & set(case.expect.sources)
        or case_key(name, case.id) in changed_cases
    ]
    by_dataset: dict[str, set[str]] = {}
    for name, case in chosen:
        by_dataset.setdefault(name, set()).add(case.id)
    subset = MappingProxyType({name: frozenset(ids) for name, ids in by_dataset.items()})
    keys = [case_key(name, case.id) for name, case in chosen]
    return Scope("short", (), changed, new, changed_cases, subset, keys, total)


def missing_cases(scope: Scope, asked: Collection[str]) -> list[str]:
    """The short run's cases (`<dataset>/<case id>`) not among `asked`, in the eval set's order."""
    return [key for key in scope.case_keys if key not in asked]
