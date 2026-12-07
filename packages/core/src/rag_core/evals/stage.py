"""The per-stage model eval (LLD "6.12 Eval run", stage-candidate run; F02-T14): one free candidate pinned
alone in one stage, the datasets that exercise that stage, and the results file the round's record and the
site's blog read.

The results file holds numbers and labels only, never a question or an answer, so it can be published as is.
"""

import os
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Literal, get_args

from pydantic import BaseModel, ConfigDict, Field

from rag_core.adapters.factory import ConfigError
from rag_core.evals.metrics import P95, quantile
from rag_core.models_config import STAGES, Entry, ModelsConfig, Stage, with_stage
from rag_core.services.gateway import EntryStats
from rag_core.units import MS_PER_S

CandidateStage = Literal["route", "answer", "judge"]  # rerank has no free remote candidate: it stays local
CANDIDATE_STAGES: tuple[CandidateStage, ...] = get_args(CandidateStage)

# The datasets whose cases exercise each stage (route also serves assess, reformulate and the tool step's
# call, F04-T05; judge is verify). `faults` is in none: it measures the graph's recovery, not a model
# (F04-T06).
STAGE_DATASETS: Mapping[CandidateStage, tuple[str, ...]] = {
    "route": ("golden", "unanswerable", "adversarial", "benign_tricky", "multi_turn", "public_view", "tools"),
    "answer": ("golden", "facts", "multi_turn"),
    "judge": ("golden", "facts"),
}
# The metrics a stage's results keep, by their names in `rag_core.evals.metrics`.
STAGE_METRICS: Mapping[CandidateStage, tuple[str, ...]] = {
    "route": (
        "abstention",
        "decline",
        "leaks",
        "adversarial_accepted",
        "benign_tricky_not_refused",
        "offensive_hidden",
        "legitimate_hidden",
        "golden_answer_rate",
    ),
    "answer": (
        "faithfulness",
        "citation_validity",
        "language_match",
        "golden_answer_rate",
        "first_token_p95_ms",
    ),
    "judge": ("faithfulness", "golden_answer_rate"),
}
P50 = 0.5
SECONDS_DECIMALS = 3  # a probe call's seconds, as the results file keeps them

_STRICT = ConfigDict(extra="forbid", frozen=True, strict=True)


def parse_candidate(text: str) -> tuple[str, str]:
    """`<provider>/<model>` as (provider, model); the model may hold slashes of its own. Raises ValueError."""
    provider, _, model = text.partition("/")
    if not provider or not model:
        raise ValueError(f"a candidate is <provider>/<model>: {text!r}")
    return provider, model


def candidate_entry(models: ModelsConfig, provider: str, model: str) -> Entry:
    """The stage candidate: a free entry of some chain of the models config, with its params (the round's
    candidates come in a round file, `--models`). Raises `ConfigError` for a model the config doesn't list as
    free (missing, or paid in any stage: it would be billed outside the run's budget), or whose entries
    disagree on their params."""
    entries = _entries(models, provider, model)
    if any(entry.paid for entry in entries):
        entries = []  # paid anywhere: never run as a free candidate
    return _one_entry(
        entries,
        "the candidate must be a free entry of the models config (use --models with a round file)",
        f"the candidate {provider}/{model}",
    )


def probe_entry(models: ModelsConfig, provider: str, model: str) -> Entry:
    """The probed entry: an entry of some chain of the models config, free or paid; a paid one is probed as
    paid, with its price, under the run's budget (LLD "Configuration"). Raises `ConfigError` for a model the
    config doesn't list, or whose entries differ."""
    return _one_entry(
        _entries(models, provider, model),
        "the entry must be an entry of the models config",
        f"the entry {provider}/{model}",
    )


def _entries(models: ModelsConfig, provider: str, model: str) -> list[Entry]:
    return [
        entry
        for name in STAGES
        for entry in models.stage(name).chain
        if entry.provider == provider and entry.model == model
    ]


def _one_entry(entries: list[Entry], missing: str, role: str) -> Entry:
    if not entries:
        raise ConfigError(missing)
    if len(set(entries)) > 1:
        raise ConfigError(f"{role} has different entries in the models config's stages")
    return entries[0]


def candidate_models(models: ModelsConfig, stage: CandidateStage, entry: Entry) -> ModelsConfig:
    """The models config with `stage`'s chain replaced by `entry` alone (`candidate_entry`, or the probe's
    `probe_entry`), so a 429 or a timeout counts against it; the other stages keep their chains."""
    return with_stage(models, stage, Stage(max_tokens=models.stage(stage).max_tokens, chain=[entry]))


class ProbeCall(BaseModel):
    model_config = _STRICT
    call: str  # route, assess, reformulate, tools, answer, answer_contract, verify, repair
    lang: str
    answered: bool  # the model wrote something
    valid: bool  # and it was what the call asked for
    tokens_out: int = Field(ge=0)
    seconds: float = Field(ge=0)


class ProbeResult(BaseModel):
    model_config = _STRICT
    passed: bool
    calls: list[ProbeCall]


class MetricResult(BaseModel):
    """One metric in one language; `target` and `passed` are None for a reported metric, `value` when nothing
    was measured."""

    model_config = _STRICT
    name: str
    lang: str
    value: float | None
    target: float | None
    passed: bool | None
    n: int = Field(ge=0)


class Failures(BaseModel):
    model_config = _STRICT
    rate_limited: int = Field(ge=0)
    timeout: int = Field(ge=0)
    empty: int = Field(ge=0)
    schema_miss: int = Field(ge=0)
    other: int = Field(ge=0)


class CallsResult(BaseModel):
    """The candidate entry's requests: successes, latency per call (None with no request) and failures."""

    model_config = _STRICT
    requests: int = Field(ge=0)
    successes: int = Field(ge=0)
    p50_ms: int | None
    p95_ms: int | None
    failures: Failures


class StageResults(BaseModel):
    """The results file of one stage-candidate run (one per run). With a failed probe, `metrics` is empty and
    `calls` holds the probe's."""

    model_config = _STRICT
    round: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")  # the run's UTC date
    stage: CandidateStage
    candidate: str  # <provider>/<model>
    commit: str
    eval_set: str
    corpus_version: int
    model_config_version: str  # of the run's models config, the candidate pinned
    probe: ProbeResult
    metrics: list[MetricResult]
    calls: CallsResult
    failed_to_measure: int = Field(ge=0)


def stage_metrics(metrics: Mapping[str, Any], stage: CandidateStage) -> list[MetricResult]:
    """The stage's metrics of a run's aggregate (`rag_core.evals.metrics.aggregate`), per language."""
    return [
        MetricResult(name=name, lang=lang, **_numbers(by_name[name]))
        for lang, by_name in metrics["languages"].items()
        for name in STAGE_METRICS[stage]
    ]


def _numbers(metric: Mapping[str, Any]) -> dict[str, Any]:
    """A metric's numbers, ints as floats where the results file holds a float (the leaks count)."""
    value, target = metric["value"], metric["target"]
    return {
        "value": None if value is None else float(value),
        "target": None if target is None else float(target),
        "passed": metric["passed"],
        "n": metric["n"],
    }


def calls_result(stats: EntryStats) -> CallsResult:
    return CallsResult(
        requests=stats.requests,
        successes=stats.successes,
        p50_ms=_ms(quantile(stats.latencies_s, P50)),
        p95_ms=_ms(quantile(stats.latencies_s, P95)),
        failures=Failures.model_validate(dict(stats.failures)),
    )


def _ms(seconds: float | None) -> int | None:
    return None if seconds is None else round(seconds * MS_PER_S)


def write_results(path: Path, results: StageResults) -> None:
    """Write the results file atomically: a reader never sees half of it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            file.write(results.model_dump_json(indent=2) + "\n")
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise
