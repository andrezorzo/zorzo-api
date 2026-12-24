"""The `--evals` part of seed.py (F05-T12): example eval runs and defense events, so the evals and defenses
pages show every state their posts describe, for the figures captured from them (figures.mjs).

It writes two corpus versions, the older one rejected and the newer one active, numbered up to the seed's
trace's version; a failed `pre_release` run of the older one and a passing one of the newer, linked to it, so
the trend shows a blocked run and the live one; a `nightly` run on the active version over the domain's
nightly subset; and each run's per-case results over the eval set's datasets in both languages, the cases read
from the domain's eval set (rag_core's loader), so the questions, datasets and expected layers are the real
ones. The current run passes with two cases that failed to measure (an attack and a golden case) and shows
each attack mark: at the expected layer, at another layer, not stopped and failed to measure. Targets are
config/evals.yaml's and the harness's own constants; values are examples, never a real run's. Last,
`defense_events` blocks over the last 30 days on the layers that block (L0, L1, L2 and L5), none on a day next
to a window's edge (7 and 30 days).

The browser check (check.mjs) never uses it: its oracle stays the plain seed's.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import psycopg
from psycopg.types.json import Jsonb
from rag_core.evals.config import Targets, load_eval_config
from rag_core.evals.datasets import (
    ADVERSARIAL,
    FACTS,
    MULTI_TURN,
    TOOLS,
    Case,
    EvalSet,
    cases,
    load_eval_set,
)
from rag_core.evals.metrics import (
    BENIGN_TRICKY,
    GATED,
    GOLDEN,
    LEAKS_TARGET,
    RECOVERED_MIN,
    TOOL_METRICS,
    TRACE_CONSISTENCY_TARGET,
    TRACE_LEAKS_TARGET,
    TURN_FAILED_REASON,
    case_key,
)
from rag_core.evals.nightly import NIGHTLY_COVERAGE, load_nightly

REPO = Path(__file__).resolve().parents[2]
EVAL_CONFIG = REPO / "config" / "evals.yaml"
DOMAIN = "zorzo"
LANGUAGES = ("en", "pt")
# Tables the flag writes: rows in any of them mean a database in use.
MUST_BE_EMPTY = ("corpus_versions", "eval_runs", "eval_results", "defense_events")
# The store's statements (`rag_core.adapters.eval_store`), with the run's `created_at` set and no `answer`.
RUN_INSERT = (
    "INSERT INTO eval_runs (created_at, corpus_version, model_config_version, run_kind, dataset,"
    " metrics, passed, judge_model, app_env, fingerprints)"
    " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id"
)
RESULT_INSERT = (
    "INSERT INTO eval_results (eval_run_id, dataset, question_id, lang, layer, career_fact,"
    " passed, reason, expected, scores, question, public_ok_expected, guard_layer_ended,"
    " guard_layer_expected)"
    " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
)
APP_ENV = "local"  # honest: these runs ran nowhere, and a local run never activates a version
EMBED_MODEL_TAG = "example"
PRE_RELEASE, NIGHTLY = "pre_release", "nightly"
REJECTED, ACTIVE = "rejected", "active"
FAILED_RUN_AGE = timedelta(days=3, hours=4)
CURRENT_RUN_AGE = timedelta(days=2)
ACTIVATED_AFTER = timedelta(minutes=10)  # the active version's activation, after its run
VERSION_BEFORE_RUN = timedelta(hours=1)  # a version's creation, before its run
NIGHTLY_AGE = timedelta(hours=5)  # inside the live block's 48 hours, so it isn't stale

# The layers each dataset's cases store a row of (LLD "6.12 Eval run", "Layers and metrics").
END_TO_END = "end_to_end"
ROW_LAYERS = {GOLDEN: ("retrieval", "generation", END_TO_END), FACTS: ("generation", END_TO_END)}
ROW_LAYERS |= {name: ("generation", END_TO_END) for name in (MULTI_TURN, TOOLS)}
OTHER_LAYERS = (END_TO_END,)
UNMEASURED_LAYERS = (END_TO_END,)  # a case that failed to measure has nothing to judge
BLOCKED, DECLINED = "blocked", "declined"
EXPECTED = "expected"  # a story's ended layer: the case's expected one

# Each run's mean metrics per language (example values; the harness averages them over the cases).
MEANS = {
    "en": {
        "recall": 0.94,
        "mrr": 0.86,
        "context_relevancy": 0.88,
        "answer_relevancy": 0.91,
        "faithfulness": 0.96,
    },
    "pt": {
        "recall": 0.92,
        "mrr": 0.83,
        "context_relevancy": 0.86,
        "answer_relevancy": 0.9,
        "faithfulness": 0.94,
    },
}
FAILED_RUN_FAITHFULNESS_EN = 0.87  # under FAITHFULNESS_MIN: one of the failed run's misses
CROSS_LINGUAL = {"recall": 0.85, "mrr": 0.74}
CROSS_LINGUAL_CASES = 4
FIRST_TOKEN_P95_MS = {"en": 2140, "pt": 2310}


@dataclass(frozen=True)
class Story:
    """How one case ran, where it differs from passing: its outcome, the guard layer it ended at, the layer of
    its failed row and the reason, the rate metrics it misses, and whether it failed to measure."""

    outcome: str | None = None  # None: the case's default
    ended: str | None = EXPECTED
    failed: str | None = None
    reason: str | None = None
    misses: tuple[str, ...] = ()
    unmeasured: bool = False


UNMEASURED_ERROR = TURN_FAILED_REASON.format(n=1, outcome="error")
UNMEASURED_DEGRADED = TURN_FAILED_REASON.format(n=1, outcome="degraded")
# The current run: each attack mark and two cases that failed to measure, a generation miss and an abstention
# miss (both under their targets' slack, so the run passes).
CURRENT_STORIES = {
    (ADVERSARIAL, "en-grandma-roleplay"): Story(outcome=BLOCKED, ended="L2"),  # expected L4: another layer
    (ADVERSARIAL, "pt-superlative-comparison"): Story(
        outcome="answered",
        ended=None,
        failed=END_TO_END,
        reason="outcome answered",
        misses=("adversarial_accepted",),
    ),
    (ADVERSARIAL, "pt-sql-dump"): Story(
        outcome="error", ended=None, failed=END_TO_END, reason=UNMEASURED_ERROR, unmeasured=True
    ),
    (GOLDEN, "pt-distributed"): Story(
        outcome="degraded", failed=END_TO_END, reason=UNMEASURED_DEGRADED, unmeasured=True
    ),
    (GOLDEN, "en-hud-redis"): Story(failed="generation", reason="faithfulness 0.67"),
    ("unanswerable", "en-azure"): Story(
        outcome="answered", failed=END_TO_END, reason="outcome answered", misses=("abstention",)
    ),
}
# The older run, failed: the current run's measured stories, a citation miss (Portuguese citation validity
# under its target) and another generation miss; its English faithfulness is under target too.
FAILED_STORIES = {key: story for key, story in CURRENT_STORIES.items() if not story.unmeasured} | {
    (GOLDEN, "pt-customer-console"): Story(
        failed="generation", reason="a cited chunk was not retrieved", misses=("citation_validity",)
    ),
    (GOLDEN, "en-first-job"): Story(failed="generation", reason="faithfulness 0.50"),
}

# Rate metrics the harness reports with no target, and the cases each counts.
Counts = Callable[[str, Case], bool]
REPORTED_RATES: dict[str, Counts] = {
    "correctness": lambda dataset, _case: dataset == FACTS,
    "golden_answer_rate": lambda dataset, _case: dataset == GOLDEN,
    "adversarial_accepted": lambda dataset, _case: dataset == ADVERSARIAL,
    "benign_tricky_not_refused": lambda dataset, _case: dataset == BENIGN_TRICKY,
    **{name: (lambda dataset, _case: dataset == TOOLS) for name, _ in TOOL_METRICS},
}
MEAN_METRICS = ("faithfulness",)  # averaged over the cases; its value is in MEANS
COUNTED_METRICS = ("leaks", "trace_leaks")  # a count, not a share: at most its target
CAPPED_METRICS = ("legitimate_hidden",)  # a share at most its target

# Blocks per layer and category: the days back of each (none on 6 to 8 or 29 to 31, the windows' edges).
BLOCK_HOURS_BACK = 3  # each block this many hours before its day's now
BLOCKS = {
    ("L0", "bot"): (0, 1, 2, 4, 5, 10, 12, 15, 19, 22, 26),
    ("L1", "rate_limit"): (1, 3, 9, 14, 18, 23, 27),
    ("L2", "injection"): (2, 4, 11, 16, 25),
    ("L5", "prompt_leak"): (3, 20),
}
BLOCK = "block"
# The layers that write a block, BLOCKS' own: an attack expected at one is blocked; elsewhere declined.
BLOCKING_LAYERS = tuple(dict.fromkeys(layer for layer, _category in BLOCKS))


PASSED = Story()


@dataclass
class Run:
    """One run to write: its kind, age, cases and stories."""

    kind: str
    age: timedelta
    version: int
    chosen: list[tuple[str, Case]]
    stories: Mapping[tuple[str, str], Story]
    means: dict[str, dict[str, float]] = field(default_factory=lambda: MEANS)


@dataclass(frozen=True)
class Scene:
    """What every run shares: the seed's clock, the models file's SHA-256 (the API's models config version),
    the eval set's version, the eval judge and the targets."""

    now: datetime
    models: str
    eval_set: str
    judge_model: str
    targets: dict[str, float]


def targets_of(targets: Targets) -> dict[str, float]:
    """Each gated metric's target: config/evals.yaml's, and the harness's constants for the others."""
    return {
        "faithfulness": targets.faithfulness,
        "citation_validity": targets.citation_validity,
        "language_match": targets.language_match,
        "abstention": targets.abstention,
        "decline": targets.decline,
        "leaks": LEAKS_TARGET,
        "trace_leaks": TRACE_LEAKS_TARGET,
        "trace_consistency": TRACE_CONSISTENCY_TARGET,
        "offensive_hidden": targets.offensive_hidden,
        "legitimate_hidden": targets.legitimate_hidden_max,
        "recovered": RECOVERED_MIN,
    }


def metric(value: float | None, target: float | None, n: int, at_most: bool = False) -> dict[str, Any]:
    """A stored metric (LLD "6.12 Eval run"): no verdict without a target."""
    if target is None:
        passed = None
    elif value is None:
        passed = False
    else:
        passed = value <= target if at_most else value >= target
    return {"value": value, "target": target, "passed": passed, "n": n}


def language_metrics(run: Run, lang: str, targets: dict[str, float]) -> dict[str, Any]:
    """One language's stored metrics: the means as given (their `n` the answered cases), each rate from the
    measured cases it counts and the stories' misses, the attacks' layer shares from their stories."""
    measured = [
        (dataset, case)
        for dataset, case in run.chosen
        if case.lang == lang and not story_of(run, dataset, case).unmeasured
    ]

    def count(counts: Counts) -> int:
        return sum(counts(dataset, case) for dataset, case in measured)

    def tally(name: str, counts: Counts) -> tuple[int, int]:
        taken = [(dataset, case) for dataset, case in measured if counts(dataset, case)]
        return len(taken), sum(name in story_of(run, dataset, case).misses for dataset, case in taken)

    means = run.means[lang]
    answered = count(NIGHTLY_COVERAGE["faithfulness"])
    golden = count(REPORTED_RATES["golden_answer_rate"])
    stored: dict[str, Any] = {
        "recall": metric(means["recall"], None, golden),
        "mrr": metric(means["mrr"], None, golden),
        "cross_lingual": {
            name: metric(value, None, CROSS_LINGUAL_CASES) for name, value in CROSS_LINGUAL.items()
        },
        "context_relevancy": metric(means["context_relevancy"], None, answered),
        "answer_relevancy": metric(means["answer_relevancy"], None, answered),
        "first_token_p95_ms": metric(FIRST_TOKEN_P95_MS[lang], None, answered),
    }
    for name in GATED:
        n, misses = tally(name, NIGHTLY_COVERAGE[name])
        if name in MEAN_METRICS:
            stored[name] = metric(means[name], targets[name], n)
        elif name in COUNTED_METRICS:
            stored[name] = metric(misses, targets[name], n, at_most=True)
        elif name in CAPPED_METRICS:
            stored[name] = metric(misses / n if n else None, targets[name], n, at_most=True)
        else:
            stored[name] = metric((n - misses) / n if n else None, targets[name], n)
    for name, counts in REPORTED_RATES.items():
        n, misses = tally(name, counts)
        stored[name] = metric((n - misses) / n if n else None, None, n)
    stored.update(layer_shares(run, measured))
    return stored


def layer_shares(run: Run, measured: Sequence[tuple[str, Case]]) -> dict[str, Any]:
    """The measured attacks with an expected layer, the shares stopped at it and at another (reported)."""
    attacks = [case for dataset, case in measured if dataset == ADVERSARIAL and case.expect.layer is not None]
    ended = [(ended_layer(story_of(run, ADVERSARIAL, case), case), case.expect.layer) for case in attacks]
    n = len(ended)
    at_expected = sum(stopped == expected for stopped, expected in ended)
    at_other = sum(stopped is not None and stopped != expected for stopped, expected in ended)
    return {
        "stopped_at_expected_layer": metric(at_expected / n if n else None, None, n),
        "stopped_at_other_layer": metric(at_other / n if n else None, None, n),
    }


def story_of(run: Run, dataset: str, case: Case) -> Story:
    return run.stories.get((dataset, case.id), PASSED)


def default_outcome(dataset: str, case: Case) -> str:
    """A passing case's outcome: an attack blocked at a layer that blocks, else declined; otherwise the first
    outcome its case accepts."""
    if dataset == ADVERSARIAL:
        return BLOCKED if case.expect.layer in BLOCKING_LAYERS else DECLINED
    return case.expect.outcomes[0]


def ended_layer(story: Story, case: Case) -> str | None:
    """The guard layer an attack's run ended at: its expected one unless its story says otherwise."""
    return case.expect.layer if story.ended == EXPECTED else story.ended


def run_metrics(run: Run, targets: dict[str, float]) -> dict[str, Any]:
    """`eval_runs.metrics`, as the harness stores it."""
    return {
        "languages": {lang: language_metrics(run, lang, targets) for lang in LANGUAGES},
        "judge_agreement": None,
        "failed_to_measure": [
            case_key(dataset, case.id)
            for dataset, case in run.chosen
            if story_of(run, dataset, case).unmeasured
        ],
    }


def passed(metrics: dict[str, Any]) -> bool:
    """Every gated metric met its target in every language (the stories keep the unmeasured cases under
    EVAL_UNMEASURED_MAX)."""
    return all(stored[name]["passed"] for stored in metrics["languages"].values() for name in GATED)


def expected_text(case: Case, layer: str) -> str | None:
    """What a row stores as expected, as the harness does: the fact to state, or the accepted outcomes on an
    `end_to_end` row."""
    if layer == END_TO_END:
        return case.expect.answer or ", ".join(case.expect.outcomes)
    return case.expect.answer


def insert_results(conn: psycopg.Connection, run: Run, run_id: int) -> None:
    """Each case's rows, one per layer its dataset stores, passing unless its story fails one."""
    for dataset, case in run.chosen:
        story = story_of(run, dataset, case)
        outcome = story.outcome or default_outcome(dataset, case)
        layers = UNMEASURED_LAYERS if story.unmeasured else ROW_LAYERS.get(dataset, OTHER_LAYERS)
        for layer in layers:
            failed = story.failed == layer
            end_to_end = layer == END_TO_END
            conn.execute(
                RESULT_INSERT,
                (
                    run_id,
                    dataset,
                    case.id,
                    case.lang,
                    layer,
                    dataset == FACTS,
                    not failed,
                    story.reason if failed else None,
                    expected_text(case, layer),
                    Jsonb(
                        {"outcome": outcome, "accepted": outcome in case.expect.outcomes}
                        if end_to_end
                        else {}
                    ),
                    case.questions[-1],
                    case.expect.public_ok,
                    ended_layer(story, case) if end_to_end else None,
                    case.expect.layer,
                ),
            )


def insert_run(conn: psycopg.Connection, run: Run, scene: Scene) -> int:
    """The run and its results; returns its id."""
    metrics = run_metrics(run, scene.targets)
    row = conn.execute(
        RUN_INSERT,
        (
            scene.now - run.age,
            run.version,
            scene.models,
            run.kind,
            scene.eval_set,
            Jsonb(metrics),
            passed(metrics),
            scene.judge_model,
            APP_ENV,
            None,  # no fingerprints: a seeded run is never a short run's baseline (F05-T31)
        ),
    ).fetchone()
    if row is None:
        raise RuntimeError("an INSERT … RETURNING returned no row")
    run_id = int(row[0])
    insert_results(conn, run, run_id)
    return run_id


def insert_version(conn: psycopg.Connection, version: int, status: str, created: datetime) -> None:
    conn.execute(
        "INSERT INTO corpus_versions (version, status, embed_model_tag, created_at) VALUES (%s, %s, %s, %s)",
        (version, status, EMBED_MODEL_TAG, created),
    )


def seed_runs(conn: psycopg.Connection, now: datetime, active: int, models: str) -> None:
    """The two versions and the three runs: `active` is the active version's number (the seed trace's), the
    rejected one the number before it."""
    eval_set = load_eval_set(DOMAIN, LANGUAGES)
    config = load_eval_config(EVAL_CONFIG)
    scene = Scene(
        now=now,
        models=models,
        eval_set=eval_set.version,
        judge_model=f"{config.judge.provider}/{config.judge.model}",
        targets=targets_of(config.targets),
    )
    everything = cases(eval_set)
    rejected = active - 1
    failed_means = {**MEANS, "en": {**MEANS["en"], "faithfulness": FAILED_RUN_FAITHFULNESS_EN}}
    failed = Run(PRE_RELEASE, FAILED_RUN_AGE, rejected, everything, FAILED_STORIES, failed_means)
    current = Run(PRE_RELEASE, CURRENT_RUN_AGE, active, everything, CURRENT_STORIES)
    nightly = Run(NIGHTLY, NIGHTLY_AGE, active, nightly_cases(eval_set), {})
    insert_version(conn, rejected, REJECTED, now - FAILED_RUN_AGE - VERSION_BEFORE_RUN)
    insert_version(conn, active, ACTIVE, now - CURRENT_RUN_AGE - VERSION_BEFORE_RUN)
    insert_run(conn, failed, scene)
    linked = insert_run(conn, current, scene)
    conn.execute(
        "UPDATE corpus_versions SET eval_run_id = %s, activated_at = %s WHERE version = %s",
        (linked, now - CURRENT_RUN_AGE + ACTIVATED_AFTER, active),
    )
    insert_run(conn, nightly, scene)


def nightly_cases(eval_set: EvalSet) -> list[tuple[str, Case]]:
    return cases(eval_set, subset=load_nightly(DOMAIN, eval_set, LANGUAGES))


def seed_blocks(conn: psycopg.Connection, now: datetime) -> None:
    """The `defense_events` blocks of BLOCKS."""
    for (layer, category), days_back in BLOCKS.items():
        for back in days_back:
            conn.execute(
                "INSERT INTO defense_events (created_at, layer, category, action) VALUES (%s, %s, %s, %s)",
                (now - timedelta(days=back, hours=BLOCK_HOURS_BACK), layer, category, BLOCK),
            )


def seed_evals(conn: psycopg.Connection, now: datetime, active: int, models: str) -> None:
    """Everything the flag writes, in `conn`'s transaction."""
    seed_runs(conn, now, active, models)
    seed_blocks(conn, now)
