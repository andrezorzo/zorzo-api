"""F02-T14 AC1: the probe command, run as a subprocess on the fixture corpus, with every model call answered
by the fake provider server (`Script`, as in the harness tests)."""

from pathlib import Path

import psycopg
from rag_core.evals.datasets import load_eval_set
from rag_evals.probe import PROBE_CASES

from tests.evals.conftest import LANGUAGES, Ran, StageDomain, ingest, run_command
from tests.evals.test_harness import Script
from tests.fakes.openrouter import FakeOpenRouter, Reply

ROUTE_ENTRY = "openrouter/test/route:free"  # the test models config's only route entry
ANSWER_MODEL = "test/answer-a:free"
# Every call of each stage's schema; the fake's assess always finds the passages enough and its answer streams
# the contract, so no case reaches reformulate or the contract fallback: the probe asks them itself.
ROUTE_CALLS = {"route", "assess", "reformulate"}
ANSWER_CALLS = {"answer", "answer_contract"}


def probe(db: str, fake: FakeOpenRouter, tmp_path: Path, domain: StageDomain, *args: str) -> Ran:
    version = ingest(db, tmp_path)
    return run_command(db, fake, tmp_path, domain, "--version", str(version), *args, module="rag_evals.probe")


def test_the_probe_cases_are_zorzos_own() -> None:
    eval_set = load_eval_set("zorzo", LANGUAGES)
    for dataset, case_id in PROBE_CASES:
        assert case_id in {c.id for c in eval_set.datasets[dataset].cases}, (dataset, case_id)
    langs = [(d, c.lang) for d, i in PROBE_CASES for c in eval_set.datasets[d].cases if c.id == i]
    assert sorted(langs) == sorted((d, lang) for d in ("golden", "multi_turn") for lang in LANGUAGES)


def test_a_probe_passes_when_every_call_of_the_stage_answers_valid_in_both_languages(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    Script(fake, stage_domain.cases)
    ran = probe(db, fake, tmp_path, stage_domain, "--stage", "route", "--entry", ROUTE_ENTRY)
    assert ran.code == 0, ran.output
    result = ran.line("probe")
    assert result["passed"] is True
    calls = result["calls"]
    assert all(c["answered"] and c["valid"] for c in calls)
    for lang in LANGUAGES:
        assert {c["call"] for c in calls if c["lang"] == lang} >= ROUTE_CALLS, calls
    # Assess never asked for a rewrite: reformulate ran only as the probe's own call, once per language.
    assert sorted(c["lang"] for c in calls if c["call"] == "reformulate") == sorted(LANGUAGES)
    lines = [x for x in ran.output.splitlines() if x.startswith("  probe ")]
    assert len(lines) == len(calls) and "probe: passed" in ran.output
    with psycopg.connect(db) as conn:  # it stores nothing
        assert conn.execute("SELECT count(*) FROM eval_runs").fetchone() == (0,)


def test_a_streamed_answer_that_isnt_the_contract_is_a_schema_miss(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    Script(fake, stage_domain.cases)
    fake.script(ANSWER_MODEL, Reply("Here is my answer, in prose."))  # the first streamed answer (English)
    entry = f"openrouter/{ANSWER_MODEL}"
    ran = probe(db, fake, tmp_path, stage_domain, "--stage", "answer", "--entry", entry)
    assert ran.code == 1, ran.output
    result = ran.line("probe")
    missed = [c for c in result["calls"] if not c["valid"]]
    assert [(c["call"], c["lang"], c["answered"]) for c in missed] == [("answer", "en", True)]
    assert "probe: FAILED: answer (en): schema_miss" in ran.output


def test_a_probe_fails_on_an_empty_answer_and_names_the_call(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    Script(fake, stage_domain.cases)
    fake.script(ANSWER_MODEL, "no_text")  # the first streamed answer (the English golden case's) ends empty
    entry = f"openrouter/{ANSWER_MODEL}"
    ran = probe(db, fake, tmp_path, stage_domain, "--stage", "answer", "--entry", entry)
    assert ran.code == 1, ran.output
    result = ran.line("probe")
    assert result["passed"] is False
    failed = [c for c in result["calls"] if not c["valid"]]
    empty = {"call": "answer", "lang": "en", "answered": False, "valid": False, "tokens_out": 0}
    assert [{k: v for k, v in c.items() if k != "seconds"} for c in failed] == [empty]
    assert "probe: FAILED: answer (en): empty" in ran.output
    for lang in LANGUAGES:  # the contract fallback too, asked by the probe in each language
        assert {c["call"] for c in result["calls"] if c["lang"] == lang} >= ANSWER_CALLS
    # Only the candidate is asked in its stage: no other answer entry, no paid one.
    assert {m for m in fake.models_called() if m.startswith("test/answer")} == {ANSWER_MODEL}
