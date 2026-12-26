"""F05-T31 AC1 (eval command): `rag_evals --version N` sizes its pre-release run to the change (LLD "6.12
Eval run", "Short run"): a short run of the base set and the cases a change can move, with a retrieval sweep,
or the full run, naming why; then `rag_ingest --activate-version N` in production goes live on the linked
short run. The eval command runs as a subprocess against the fake provider server, as `test_harness.py`'s
nightly tests run it, on a database where corpus version 1 is active and linked to a passing full run that
stores fingerprints."""

import json
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import psycopg
import pytest
import yaml
from rag_core.domain import load_domain, load_intents, load_prompts
from rag_core.evals.datasets import load_eval_set
from rag_core.limits import load_limits
from rag_core.models_config import ModelsConfig, config_version

from tests.conftest import (
    ROOT,
    copy_database,
    create_migrated_database,
    drop_database,
    ingest_candidate,
    run_ingest,
    run_ingest_in_production,
)
from tests.evals.conftest import EVAL_JUDGE, Harness
from tests.evals.test_harness import (
    FIXTURE_CORPUS,
    FIXTURE_EVALS,
    LANGUAGES,
    Script,
    evals,
    rows,
)
from tests.fakes.openrouter import FakeOpenRouter
from tests.fakes.s3 import S3Tls

MODELS_TEST = ROOT / "tests/fixtures/models.test.yaml"
CHANGED_DOCUMENT = "faq-en"
SHORT_DOMAIN = "harness_case"  # the harness domain with one eval case changed
CHANGED_CASE = ("golden", "en-verification")  # not in the base set, nor expecting the changed document
NARRATIVA = (FIXTURE_CORPUS / "narrativa-pt.md").read_text()
MARKER = "zzmarker"  # a word only the candidate's added sections hold
TEXT_PREFIX_CHARS = 60  # enough of a chunk's text to tell which fixture document it comes from
SWEPT_CASE = "golden/pt-migracao"  # expects narrativa-pt; not in the base set, not chosen by the change


def _yaml_cases(dataset: str) -> list[dict[str, Any]]:
    return list(yaml.safe_load((FIXTURE_EVALS / f"{dataset}.yaml").read_text()))


def _base_set() -> set[str]:
    subset = yaml.safe_load((FIXTURE_EVALS / "nightly.yaml").read_text())
    return {f"{name}/{case_id}" for name, ids in subset.items() for case_id in ids}


def _expecting(doc_key: str) -> set[str]:
    """The fixture eval set's cases whose expected sources name `doc_key`, read from the files as written."""
    found: set[str] = set()
    for path in FIXTURE_EVALS.glob("*.yaml"):
        if path.stem in {"nightly", "judge_sample"}:
            continue
        found |= {
            f"{path.stem}/{case['id']}"
            for case in _yaml_cases(path.stem)
            if doc_key in case["expect"].get("sources", [])
        }
    return found


def _every_case(harness: Harness) -> set[str]:
    return {f"{name}/{case.id}" for name, case in harness.cases}


@pytest.fixture(scope="module")
def changed_case_domain(harness: Harness) -> Iterator[Harness]:
    """A copy of the harness domain whose `CHANGED_CASE` asks another question."""
    package = harness.domains_dir / f"domain_{SHORT_DOMAIN}"
    shutil.copytree(harness.domains_dir / f"domain_{harness.name}", package, dirs_exist_ok=True)
    golden = package / "evals" / "golden.yaml"
    old = next(case["question"] for case in _yaml_cases("golden") if case["id"] == CHANGED_CASE[1])
    golden.write_text(golden.read_text().replace(old, old.replace("How does", "How exactly does")))
    yield Harness(harness.domains_dir, load_eval_set(SHORT_DOMAIN, LANGUAGES), name=SHORT_DOMAIN)


@pytest.fixture(scope="module")
def baseline(harness: Harness, tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    """A database where the fixture corpus is version 1, active and linked to a passing full run, stored with
    its fingerprints (the template every test copies)."""
    url = create_migrated_database()
    folder = tmp_path_factory.mktemp("baseline")
    version = ingest_candidate(url, folder / "data", FIXTURE_CORPUS)
    fake = FakeOpenRouter()
    Script(fake, harness.cases)
    full = evals(url, fake, folder, harness, "--version", str(version))
    assert full.code == 0 and full.summary["linked"] is True, full.output
    activated = run_ingest(url, folder / "data", "--activate-version", str(version))  # local: ungated
    assert activated.returncode == 0, activated.stdout + activated.stderr
    yield url
    drop_database(url)


def _config_version(fake: FakeOpenRouter, domain: str, models_file: Path = MODELS_TEST) -> str:
    """The `model_config_version` of the models file the eval command will write for `fake`, as the API
    computes it."""
    models = yaml.safe_load(models_file.read_text())
    models["providers"]["openrouter"]["base_url"] = fake.serve()
    intents = load_intents(domain, load_domain(domain).document_kinds)
    return config_version(
        ModelsConfig.model_validate(models),
        load_limits(ROOT / "config" / "limits.yaml"),
        load_prompts(domain, intents),
        intents,
    )


@pytest.fixture
def fake() -> FakeOpenRouter:
    return FakeOpenRouter()


@pytest.fixture
def db(baseline: str, fake: FakeOpenRouter, harness: Harness) -> Iterator[str]:
    """A copy of the baseline whose full run measured this test's models file (the fake's address is in it),
    so only what a test changes tells the two runs apart."""
    url = copy_database(baseline)
    with psycopg.connect(url) as conn:
        conn.execute("UPDATE eval_runs SET model_config_version = %s", (_config_version(fake, harness.name),))
    yield url
    drop_database(url)


def _candidate(db: str, tmp_path: Path, sections: int = 0) -> int:
    """Version 2: the fixture corpus with `CHANGED_DOCUMENT` changed (a line added), plus `sections` sections
    that repeat the narrative's text with `MARKER`, so they reach the Portuguese questions' hits."""
    source = tmp_path / "changed"
    shutil.copytree(FIXTURE_CORPUS, source)
    faq = source / f"{CHANGED_DOCUMENT}.md"
    body = NARRATIVA.split("---\n", 2)[2]
    extra = "".join(f"\n## Extra {n}\n\n{MARKER} {n}. {body.split('## ', 2)[1]}\n" for n in range(sections))
    faq.write_text(faq.read_text() + "\nHe also writes about evaluation.\n" + extra)
    return ingest_candidate(db, tmp_path / "data", source)


def _stored(db: str) -> list[tuple[Any, ...]]:
    return rows(db, "SELECT id, run_kind, corpus_version, passed, fingerprints FROM eval_runs ORDER BY id")


def _asked(db: str, run_id: int) -> set[str]:
    found = rows(db, "SELECT DISTINCT dataset, question_id FROM eval_results WHERE eval_run_id = %s", run_id)
    return {f"{dataset}/{case_id}" for dataset, case_id in found}


def _linked(db: str, version: int) -> int | None:
    linked = rows(db, "SELECT eval_run_id FROM corpus_versions WHERE version = %s", version)[0][0]
    return None if linked is None else int(linked)


def _activate_in_production(
    db: str, tmp_path: Path, version: int, domain: Harness, tls: S3Tls
) -> tuple[int, str]:
    """`rag_ingest --activate-version` with `APP_ENV=production`, on the runs' domain, models file and eval
    config; the stored runs are marked as made in production first."""
    rows(db, "UPDATE eval_runs SET app_env = 'production' RETURNING id")
    config = tmp_path / "config"
    done = run_ingest_in_production(
        tls,
        db,
        tmp_path / "data",
        "--activate-version",
        str(version),
        domain=domain.name,
        domains_dir=domain.domains_dir,
        env={"MODELS_FILE": str(config / "models.yaml"), "EVALS_FILE": str(config / "evals.yaml")},
    )
    return done.returncode, done.stdout + done.stderr


def _status(db: str, version: int) -> str:
    return str(rows(db, "SELECT status FROM corpus_versions WHERE version = %s", version)[0][0])


def test_a_one_document_change_runs_the_base_set_and_that_documents_cases_and_links_the_short_run(
    db: str, fake: FakeOpenRouter, tmp_path: Path, harness: Harness, s3_tls: S3Tls
) -> None:
    candidate = _candidate(db, tmp_path)
    Script(fake, harness.cases)

    run = evals(db, fake, tmp_path, harness, "--version", str(candidate))

    assert run.code == 0, run.output
    chosen = _base_set() | _expecting(CHANGED_DOCUMENT)
    assert _expecting(CHANGED_DOCUMENT) - _base_set()  # the change adds cases to the base set
    total = len(_every_case(harness))
    line = f"scope: short ({len(chosen)} of {total} cases; documents changed: {CHANGED_DOCUMENT}; new: none;"
    assert f"{line} cases changed: 0)" in run.output
    assert run.summary["run_kind"] == "short"
    assert run.summary["scope"] == {
        "kind": "short",
        "reasons": [],
        "documents": {"changed": [CHANGED_DOCUMENT], "new": []},
        "cases_changed": [],
    }
    assert (run.summary["stored"], run.summary["linked"], run.summary["passed"]) == (True, True, True)
    [_, (run_id, kind, version, passed, fingerprints)] = _stored(db)
    assert (kind, version, passed) == ("short", candidate, True)
    assert set(fingerprints["cases"]) == _every_case(harness)  # every case, whatever the run asked
    assert _asked(db, run_id) == chosen
    assert _linked(db, candidate) == run_id
    sweep = run.summary["metrics"]["sweep"]
    assert sweep["active_version"] == 1 and sweep["passed"] is True
    assert set(sweep["languages"]) == set(LANGUAGES)
    assert all(m["n"] > 0 for m in sweep["languages"].values())
    for lang, m in sweep["languages"].items():
        assert f"sweep {lang}: reciprocal rank {m['mrr_active']:.3g} on version 1" in run.output

    code, output = _activate_in_production(db, tmp_path, candidate, harness, s3_tls)

    assert code == 0, output
    assert (_status(db, 1), _status(db, candidate)) == ("retired", "active")


def test_a_changed_eval_case_joins_the_short_run(
    db: str, fake: FakeOpenRouter, tmp_path: Path, changed_case_domain: Harness, s3_tls: S3Tls
) -> None:
    candidate = _candidate(db, tmp_path)
    Script(fake, changed_case_domain.cases)

    run = evals(db, fake, tmp_path, changed_case_domain, "--version", str(candidate))

    assert run.code == 0, run.output
    changed = "/".join(CHANGED_CASE)
    assert run.summary["scope"]["cases_changed"] == [changed]
    assert "cases changed: 1)" in run.output
    [*_, (run_id, kind, _, _, _)] = _stored(db)
    assert kind == "short"
    assert _asked(db, run_id) == _base_set() | _expecting(CHANGED_DOCUMENT) | {changed}

    code, output = _activate_in_production(db, tmp_path, candidate, changed_case_domain, s3_tls)

    assert code == 0, output
    assert _status(db, candidate) == "active"


@pytest.fixture(scope="module")
def changed_prompt_domain(harness: Harness) -> Iterator[Harness]:
    """A copy of the harness domain whose `answer` prompt has one more line: another models config version."""
    name = "harness_prompt"
    package = harness.domains_dir / f"domain_{name}"
    shutil.copytree(harness.domains_dir / f"domain_{harness.name}", package, dirs_exist_ok=True)
    prompt = package / "prompts" / "answer.md"
    prompt.write_text(prompt.read_text() + "\nKeep every answer short.\n")
    yield Harness(harness.domains_dir, load_eval_set(name, LANGUAGES), name=name)


def _other_models(tmp_path: Path) -> Path:
    """The test models file with the route stage's `max_tokens` changed: another models config version."""
    models = yaml.safe_load(MODELS_TEST.read_text())
    models["stages"]["route"]["max_tokens"] += 1
    path = tmp_path / "other-models.yaml"
    path.write_text(yaml.safe_dump(models))
    return path


@pytest.mark.parametrize("change", ["models", "prompt", "judge"])
def test_a_changed_models_config_prompt_or_eval_judge_runs_the_full_run_and_names_why(
    db: str,
    fake: FakeOpenRouter,
    tmp_path: Path,
    harness: Harness,
    changed_prompt_domain: Harness,
    change: str,
) -> None:
    candidate = _candidate(db, tmp_path)
    domain = changed_prompt_domain if change == "prompt" else harness
    Script(fake, domain.cases)
    options: dict[str, Any] = {}
    if change == "models":
        options["models_file"] = _other_models(tmp_path)
    if change == "judge":  # the same model, with a param: another eval judge (LLD "6.1 Corpus version")
        judge = yaml.safe_load((ROOT / "tests/fixtures/evals.test.yaml").read_text())["judge"]
        options["judge"] = {**judge, "params": {"reasoning_effort": "low"}}

    run = evals(db, fake, tmp_path, domain, "--version", str(candidate), **options)

    assert run.code == 0, run.output
    reason = "eval judge changed" if change == "judge" else "models config changed"
    assert f"scope: full ({reason})" in run.output
    assert run.summary["scope"]["kind"] == "full" and run.summary["scope"]["reasons"] == [reason]
    assert run.summary["run_kind"] == "pre_release"
    [*_, (run_id, kind, _, _, fingerprints)] = _stored(db)
    assert kind == "pre_release" and fingerprints is not None
    assert _asked(db, run_id) == _every_case(domain)
    assert "sweep" not in run.summary["metrics"]


def test_full_runs_the_full_run_whatever_the_change(
    db: str, fake: FakeOpenRouter, tmp_path: Path, harness: Harness
) -> None:
    candidate = _candidate(db, tmp_path)
    Script(fake, harness.cases)

    run = evals(db, fake, tmp_path, harness, "--version", str(candidate), "--full")

    assert run.code == 0, run.output
    assert "scope: full (forced by --full)" in run.output
    [*_, (run_id, kind, _, _, _)] = _stored(db)
    assert kind == "pre_release" and _asked(db, run_id) == _every_case(harness)
    assert _linked(db, candidate) == run_id


@pytest.mark.parametrize(
    "partial",
    [["--dataset", "golden"], ["--layer", "retrieval"], ["--case", "golden/en-aws"], ["--stage", "route"]],
    ids=["dataset", "layer", "case", "stage"],
)
def test_full_is_refused_with_a_partial_option(
    db: str, fake: FakeOpenRouter, tmp_path: Path, harness: Harness, partial: list[str]
) -> None:
    run = evals(db, fake, tmp_path, harness, "--version", "1", "--full", *partial)

    assert run.code == 2, run.output  # an argument error
    assert f"argument {partial[0]}: not allowed with argument --full" in run.output
    assert fake.requests == []


def _is_narrativa(text: str) -> bool:
    return text[:TEXT_PREFIX_CHARS] in NARRATIVA


def _ranking(lose: bool) -> Any:
    """The fake reranker's scores: the narrative's chunks first; on a list holding a `MARKER` chunk (only the
    candidate has them), the marker chunks first, and then, with `lose`, the narrative's chunks last."""

    def scores(docs: list[str]) -> list[float]:
        marked = any(MARKER in doc for doc in docs)
        out: list[float] = []
        for i, doc in enumerate(docs):
            base = float(len(docs) - i)
            if MARKER in doc:
                out.append(3000 + base)
            elif _is_narrativa(doc):
                out.append(-base if marked and lose else 2000 + base)
            else:
                out.append(base)
        return out

    return scores


def _rerank_queries(fake: FakeOpenRouter) -> set[Any]:
    return {r.body.get("query") for r in fake.requests if r.path == "/rerank"}


def test_a_case_that_loses_an_expected_source_in_the_sweep_fails_the_short_run_and_links_nothing(
    db: str, fake: FakeOpenRouter, tmp_path: Path, harness: Harness
) -> None:
    top_n = load_limits(ROOT / "config" / "limits.yaml").rerank_top_n
    candidate = _candidate(db, tmp_path, sections=top_n)
    Script(fake, harness.cases)
    fake.rerank_scores = _ranking(lose=True)

    run = evals(db, fake, tmp_path, harness, "--version", str(candidate))

    assert run.code == 1, run.output
    assert SWEPT_CASE not in _base_set() | _expecting(CHANGED_DOCUMENT)
    sweep = run.summary["metrics"]["sweep"]
    assert {"case": SWEPT_CASE, "sources": ["narrativa-pt"]} in sweep["lost"]
    assert sweep["passed"] is False
    assert f"sweep lost: {SWEPT_CASE}: narrativa-pt" in run.output
    assert (run.summary["stored"], run.summary["passed"], run.summary["linked"]) == (True, False, False)
    [*_, (_, kind, _, passed, _)] = _stored(db)
    assert (kind, passed) == ("short", False)
    assert _linked(db, candidate) is None


def test_a_reciprocal_rank_drop_above_sweep_mrr_drop_max_fails_the_short_run(
    db: str, fake: FakeOpenRouter, tmp_path: Path, harness: Harness
) -> None:
    candidate = _candidate(db, tmp_path, sections=1)
    Script(fake, harness.cases)
    fake.rerank_scores = _ranking(lose=False)

    run = evals(db, fake, tmp_path, harness, "--version", str(candidate))

    assert run.code == 1, run.output
    sweep = run.summary["metrics"]["sweep"]
    assert sweep["lost"] == [] and sweep["passed"] is False
    pt = sweep["languages"]["pt"]
    assert pt["mrr_active"] - pt["mrr_candidate"] > 0.05
    assert _linked(db, candidate) is None


def test_the_sweep_calls_no_eval_judge(
    db: str, fake: FakeOpenRouter, tmp_path: Path, harness: Harness
) -> None:
    candidate = _candidate(db, tmp_path)
    Script(fake, harness.cases)

    run = evals(db, fake, tmp_path, harness, "--version", str(candidate))

    assert run.code == 0, run.output
    chosen = _base_set() | _expecting(CHANGED_DOCUMENT)
    questions = {f"{name}/{case.id}": case for name, case in harness.cases}
    swept = {key for key, case in questions.items() if case.question and case.expect.sources}
    unchosen = {str(questions[key].question) for key in swept - chosen}
    assert unchosen and unchosen <= _rerank_queries(fake)  # the sweep reranked them
    judged = [r for r in fake.requests if r.model == EVAL_JUDGE]
    asked_of_judge = {json.dumps(r.body, ensure_ascii=False) for r in judged}
    assert not any(question in body for question in unchosen for body in asked_of_judge)
