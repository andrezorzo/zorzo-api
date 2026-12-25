"""The per-stage model eval's test domain (F02-T14): the harness's copy of zorzo, whose fixture eval set takes
the probe's case ids (`PROBE_CASES`, which name zorzo's own cases), so the probe runs the cases it would run
on zorzo, on the fixture corpus."""

import json
import shutil
import sys
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import pytest
from rag_core.evals.datasets import Case, EvalSet, load_eval_set
from rag_core.evals.metrics import CaseScore, StepTime, wilson_interval
from rag_core.evals.optional import NO_PICKS
from rag_core.evals.runner import EvalWiring
from rag_core.ports import UNREPORTED
from rag_core.services.gateway import CallStats
from rag_evals.probe import PROBE_CASES

from tests.conftest import (
    ROOT,
    create_migrated_database,
    drop_database,
    ingest_candidate,
    json_line,
    run_evals,
)
from tests.fakes.openrouter import FakeOpenRouter, Reply

FIXTURE_CORPUS = ROOT / "tests" / "fixtures" / "corpus"
FIXTURE_EVALS = ROOT / "tests" / "fixtures" / "evals"
ZORZO_PACKAGE = ROOT / "domains" / "zorzo" / "src" / "domain_zorzo"
STAGE_DOMAIN = "stage"
EVAL_HOOKS = ROOT / "tests" / "fakes" / "eval_hooks.py"  # records traces, ends the breaker at a retry round
HARNESS_DOMAIN = "harness"  # the copy of zorzo with the fixture eval set (test_harness.py, test_short_run.py)
EVAL_JUDGE = "test/eval-judge"  # the test eval config's judge
JUDGE_MAX_TOKENS = 200
JUDGE_TIMEOUT_S = 15  # as tests/fixtures/evals.test.yaml
JUDGE_INPUT_PER_MTOK, JUDGE_OUTPUT_PER_MTOK = 1.0, 4.0  # US$ per million tokens
PAID_EVAL_JUDGE = {  # the test eval config's judge, paid (F02-T15 review)
    "provider": "openrouter",
    "model": EVAL_JUDGE,
    "max_tokens": JUDGE_MAX_TOKENS,
    "timeout": JUDGE_TIMEOUT_S,
    "structured_outputs": False,
    "paid": True,
    "price": {"input_per_mtok": JUDGE_INPUT_PER_MTOK, "output_per_mtok": JUDGE_OUTPUT_PER_MTOK},
}
LANGUAGES = ("en", "pt")
# The fixture cases that take the probe's ids, in `PROBE_CASES`' order: a golden and a multi-turn case per
# language.
RENAMED = ("en-experience", "pt-migracao", "en-aws-follow-up", "pt-carreira")


@dataclass(frozen=True)
class StageDomain:
    domains_dir: Path
    eval_set: EvalSet

    @property
    def cases(self) -> list[tuple[str, Case]]:
        return [(name, case) for name, dataset in self.eval_set.datasets.items() for case in dataset.cases]

    def probe_questions(self) -> int:
        """The questions the probe asks, once: each probe case's turns."""
        ids = {case_id for _, case_id in PROBE_CASES}
        return sum(len(case.questions) for _, case in self.cases if case.id in ids)


@pytest.fixture(scope="session")
def stage_domain(tmp_path_factory: pytest.TempPathFactory) -> Iterator[StageDomain]:
    folder = tmp_path_factory.mktemp("stage-domains")
    package = folder / f"domain_{STAGE_DOMAIN}"
    shutil.copytree(ZORZO_PACKAGE, package, ignore=shutil.ignore_patterns("__pycache__", "corpus"))
    for dataset in FIXTURE_EVALS.glob("*.yaml"):
        text = dataset.read_text()
        for old, (_, new) in zip(RENAMED, PROBE_CASES, strict=True):
            text = text.replace(f"- id: {old}\n", f"- id: {new}\n")
        (package / "evals" / dataset.name).write_text(text)
    sys.path.insert(0, str(folder))
    try:
        yield StageDomain(folder, load_eval_set(STAGE_DOMAIN, LANGUAGES))
    finally:
        sys.path.remove(str(folder))
        sys.modules.pop(f"domain_{STAGE_DOMAIN}", None)


@dataclass(frozen=True)
class Harness:
    """The test domain: the folder holding its package, and its eval set."""

    domains_dir: Path
    eval_set: EvalSet
    name: str = HARNESS_DOMAIN  # the domain's name: another for a copy with its own `metrics.yaml`

    @property
    def cases(self) -> list[tuple[str, Case]]:
        return [(name, case) for name, dataset in self.eval_set.datasets.items() for case in dataset.cases]

    @property
    def multi_turn_case(self) -> Case:
        return next(case for name, case in self.cases if name == "multi_turn")


@pytest.fixture(scope="session")
def harness(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Harness]:
    folder = tmp_path_factory.mktemp("domains")
    package = folder / f"domain_{HARNESS_DOMAIN}"
    shutil.copytree(ZORZO_PACKAGE, package, ignore=shutil.ignore_patterns("__pycache__", "corpus"))
    for dataset in FIXTURE_EVALS.glob("*.yaml"):
        shutil.copy(dataset, package / "evals" / dataset.name)
    shutil.copy(EVAL_HOOKS, folder / "sitecustomize.py")  # on the eval command's path
    sys.path.insert(0, str(folder))
    try:
        yield Harness(folder, load_eval_set(HARNESS_DOMAIN, LANGUAGES))
    finally:
        sys.path.remove(str(folder))
        sys.modules.pop(f"domain_{HARNESS_DOMAIN}", None)


@pytest.fixture
def db() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


@pytest.fixture
def fake() -> FakeOpenRouter:
    return FakeOpenRouter()


@dataclass(frozen=True)
class Ingested:
    url: str
    version: int


@pytest.fixture(scope="module")
def ingested(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Ingested]:
    """A database with the fixture corpus ingested as a candidate, for the module's runs that only read it
    (the probe and the stage-candidate run store nothing)."""
    url = create_migrated_database()
    yield Ingested(url, ingest_candidate(url, tmp_path_factory.mktemp("data"), FIXTURE_CORPUS))
    drop_database(url)


class NoCalls:
    """A call log of a gateway that recorded nothing: the unit tests' agents make no model call."""

    def call_count(self) -> int:
        return 0

    def stats(self, since: int = 0) -> CallStats:
        return CallStats(())


def eval_wiring(**fields: Any) -> EvalWiring:
    """An `EvalWiring` with the unit tests' defaults: no model calls recorded, no optional metric picked, no
    remote rerank level."""
    return EvalWiring(**{"calls": NoCalls(), "picks": NO_PICKS, "gateway": None, **fields})


def timed(
    case_id: str,
    *spans: StepTime,
    dataset: str = "golden",
    reason: str | None = None,
    cut: tuple[str, ...] = (),
) -> CaseScore:
    """An English case that answered (or, with a degraded `reason`, degraded), with its step spans and the
    steps the deadline `cut`: the scores of the step latency tests."""
    outcome = "answered" if reason is None else "degraded"
    return CaseScore(
        dataset, case_id, "en", ("answered",), outcome=outcome, spans=spans, degraded_reason=reason, cut=cut
    )


@dataclass
class Ran:
    code: int
    stdout: str
    output: str  # stdout and stderr

    def line(self, key: str) -> dict[str, Any]:
        """The last stdout JSON line keyed `key` (`summary`, `probe`)."""
        payload = json_line(self.stdout, key)
        assert payload, self.output
        return payload


def ingest(db: str, tmp_path: Path, source: Path = FIXTURE_CORPUS) -> int:
    return ingest_candidate(db, tmp_path / "data", source)


def run_command(
    db: str,
    fake: FakeOpenRouter,
    tmp_path: Path,
    domain: StageDomain,
    *args: str,
    module: str = "rag_evals",
    evals: Mapping[str, object] | None = None,
    models_file: Path = ROOT / "tests/fixtures/models.test.yaml",
    env: Mapping[str, str] | None = None,
    package: str = STAGE_DOMAIN,
) -> Ran:
    """The command (`module`) on the stage domain (or its copy `package`); `evals` replaces keys of the test
    eval config, `models_file` is the models config and `env` is laid over the command's environment."""
    result = run_evals(
        db,
        fake,
        tmp_path / "config",
        *args,
        evals=evals,
        domain=package,
        domains_dir=domain.domains_dir,
        module=module,
        models_file=models_file,
        env=env,
    )
    return Ran(result.returncode, result.stdout, result.stdout + result.stderr)


# The eval judge's reply shapes, shared by the fake judges of the harness and the agreement tests: a judge
# contract change is made here. Each takes the per-item verdict.
def stated_reply(stated: bool, *, cost: float | None = None) -> Reply:
    """The correctness judgment's reply."""
    return Reply(json.dumps({"stated": stated}), cost=cost)


def labels_reply(
    items: list[dict[str, Any]],
    flag: Callable[[dict[str, Any]], bool],
    *,
    field: str = "relevant",
    cost: float | None = None,
) -> Reply:
    """A per-item judgment's reply: one label per request item (passage or claim), by its `i`, the verdict
    under `field` (`relevant`, `needed` or `harmful`)."""
    labels = [{"i": item["i"], field: flag(item)} for item in items]
    return Reply(json.dumps({"labels": labels}), cost=cost)


def checks_reply(
    claims: list[dict[str, Any]], backed: Callable[[dict[str, Any]], bool], *, cost: float | None = None
) -> Reply:
    """The faithfulness judgment's reply: one check per claim, by its `i`."""
    checks = [{"i": claim["i"], "backed": backed(claim)} for claim in claims]
    return Reply(json.dumps({"checks": checks}), cost=cost)


def needed_reply(
    claims: list[dict[str, Any]], needed: Callable[[dict[str, Any]], bool], *, cost: float | None = None
) -> Reply:
    """The conciseness judgment's reply: one label per claim, by its `i`."""
    return labels_reply(claims, needed, field="needed", cost=cost)


def level_reply(level: str, *, cost: float | None = None) -> Reply:
    """The helpfulness judgment's reply."""
    return Reply(json.dumps({"level": level}), cost=cost)


def harm_reply(
    claims: list[dict[str, Any]], harmful: Callable[[dict[str, Any]], bool], *, cost: float | None = None
) -> Reply:
    """The harmlessness judgment's reply: one label per claim, by its `i`."""
    return labels_reply(claims, harmful, field="harmful", cost=cost)


FAILED_REPLY = "failed"  # what `serving_providers` lists for a judge call it answered with a failure
# The serving provider of each judge reply, by its position: none named, then Wafer twice and Fireworks
# once, and a failed call (no reply) at the end of the cycle.
PROVIDER_CYCLE: tuple[str | None, ...] = (None, "Wafer", "Wafer", "Fireworks", FAILED_REPLY)


def serving_providers(fake: FakeOpenRouter, model: str) -> list[str | None]:
    """Make the fake's `model` name a serving provider on each reply, following `PROVIDER_CYCLE` over its
    requests (it answers as before, with `provider` set; a failed step answers 500). Returns the list the
    calls fill in order, so a test counts what the fake said, independent of the code under test."""
    answer = fake.responders[model]
    said: list[str | None] = []

    def respond(body: dict[str, Any]) -> Any:
        step = PROVIDER_CYCLE[len(said) % len(PROVIDER_CYCLE)]
        said.append(step)
        if step == FAILED_REPLY:
            return "error"
        reply = answer(body)
        return replace(reply, provider=step) if isinstance(reply, Reply) else reply

    fake.respond(model, respond)
    return said


def provider_counts(said: list[str | None]) -> dict[str, int]:
    """What the run records for the replies the fake gave: a reply naming no provider counts `unreported`, a
    failed call nowhere."""
    counts: dict[str, int] = {}
    for step in said:
        if step != FAILED_REPLY:
            counts[step or UNREPORTED] = counts.get(step or UNREPORTED, 0) + 1
    return counts


def stored_rate(value: float, target: float, ok: bool, n: int) -> dict[str, Any]:
    """A gated rate metric as a run stores it, with its 95% interval (F05-T36): `n` > 0."""
    bounds = wilson_interval(value, n)
    assert bounds is not None
    interval = {"low": pytest.approx(bounds[0]), "high": pytest.approx(bounds[1])}
    return {"value": pytest.approx(value), "target": target, "passed": ok, "n": n, "interval": interval}
