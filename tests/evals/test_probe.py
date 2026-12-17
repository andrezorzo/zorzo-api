"""F02-T14 AC1: the probe command, run as a subprocess on the fixture corpus, with every model call answered
by the fake provider server (`Script`, as in the harness tests)."""

import json
import shutil
from pathlib import Path
from typing import Any

from rag_core.evals.datasets import load_eval_set
from rag_core.evals.stage import STAGE_DATASETS, ProbeCall
from rag_core.services.gateway import OK, CallRecord, Outcome
from rag_evals.probe import PROBE_CASES, PROBE_FAILURE_MAX, checked_datasets, probe_problems

from tests.conftest import count_rows
from tests.evals.conftest import FIXTURE_CORPUS, LANGUAGES, Ingested, Ran, StageDomain, ingest, run_command
from tests.evals.test_harness import Script
from tests.fakes.openrouter import Behavior, FakeOpenRouter, Reply

ROUTE_ENTRY = "openrouter/test/route:free"  # the test models config's only route entry
ANSWER_MODEL = "test/answer-a:free"
# Every call of each stage's schema; the fake's assess always finds the passages enough and its answer streams
# the contract, so no case reaches reformulate or the contract fallback: the probe asks them itself.
ROUTE_CALLS = {"route", "assess", "reformulate"}
ANSWER_CALLS = {"answer", "answer_contract"}
PAID_ANSWER = "test/answer-paid"  # the answer chain's paid entry


PROBE_MODULE = "rag_evals.probe"


def probe(ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, domain: StageDomain, *args: str) -> Ran:
    return run_command(
        ingested.url, fake, tmp_path, domain, "--version", str(ingested.version), *args, module=PROBE_MODULE
    )


def test_the_probe_cases_are_zorzos_own() -> None:
    eval_set = load_eval_set("zorzo", LANGUAGES)
    for dataset, case_id in PROBE_CASES:
        assert case_id in {c.id for c in eval_set.datasets[dataset].cases}, (dataset, case_id)
    langs = [(d, c.lang) for d, i in PROBE_CASES for c in eval_set.datasets[d].cases if c.id == i]
    assert sorted(langs) == sorted((d, lang) for d in ("golden", "multi_turn") for lang in LANGUAGES)


def test_a_probe_passes_when_every_call_of_the_stage_answers_valid_in_both_languages(
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    Script(fake, stage_domain.cases)
    ran = probe(ingested, fake, tmp_path, stage_domain, "--stage", "route", "--entry", ROUTE_ENTRY)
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
    assert count_rows(ingested.url, "eval_runs") == 0  # it stores nothing


def test_a_streamed_answer_that_isnt_the_contract_is_recorded_as_a_schema_miss(
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    Script(fake, stage_domain.cases)
    fake.script(ANSWER_MODEL, Reply("Here is my answer, in prose."))  # the first streamed answer (English)
    entry = f"openrouter/{ANSWER_MODEL}"
    ran = probe(ingested, fake, tmp_path, stage_domain, "--stage", "answer", "--entry", entry)
    result = ran.line("probe")
    missed = [c for c in result["calls"] if not c["valid"]]
    assert [(c["call"], c["lang"], c["answered"]) for c in missed] == [("answer", "en", True)]
    assert "probe answer en: FAIL schema_miss" in ran.output
    # One failed call among the probe's is within `PROBE_FAILURE_MAX`: every call answered valid elsewhere.
    assert ran.code == 0 and result["passed"] is True, ran.output


def test_an_empty_answer_is_recorded_and_named(
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    Script(fake, stage_domain.cases)
    fake.script(ANSWER_MODEL, "no_text")  # the first streamed answer (the English golden case's) ends empty
    entry = f"openrouter/{ANSWER_MODEL}"
    ran = probe(ingested, fake, tmp_path, stage_domain, "--stage", "answer", "--entry", entry)
    result = ran.line("probe")
    failed = [c for c in result["calls"] if not c["valid"]]
    empty = {"call": "answer", "lang": "en", "answered": False, "valid": False, "tokens_out": 0}
    assert [{k: v for k, v in c.items() if k != "seconds"} for c in failed] == [empty]
    assert "probe answer en: FAIL empty" in ran.output
    assert ran.code == 0 and result["passed"] is True, ran.output  # a lone failed call among the probe's
    for lang in LANGUAGES:  # the contract fallback too, asked by the probe in each language
        assert {c["call"] for c in result["calls"] if c["lang"] == lang} >= ANSWER_CALLS
    # Only the candidate is asked in its stage: no other answer entry, no paid one.
    assert {m for m in fake.models_called() if m.startswith("test/answer")} == {ANSWER_MODEL}


def test_a_probe_whose_calls_keep_failing_fails_and_names_why(
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    Script(fake, stage_domain.cases)
    fake.always(ANSWER_MODEL, "no_text")  # every call to the entry ends empty
    entry = f"openrouter/{ANSWER_MODEL}"
    ran = probe(ingested, fake, tmp_path, stage_domain, "--stage", "answer", "--entry", entry)
    assert ran.code == 1, ran.output
    assert ran.line("probe")["passed"] is False
    assert "probe: FAILED: answer never answered valid in en" in ran.output
    assert f"calls failed (at most {PROBE_FAILURE_MAX:.0%})" in ran.output


def test_a_forced_call_that_fails_once_is_asked_again(
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    Script(fake, stage_domain.cases)
    # The first reformulate (a call only the probe forces) gets a 429, then the entry cools down for 1 s.
    fake.script_schema("ReformulateResult", "rate_limited_briefly")
    ran = probe(ingested, fake, tmp_path, stage_domain, "--stage", "route", "--entry", ROUTE_ENTRY)
    assert ran.code == 0, ran.output
    reformulate = [(c["lang"], c["valid"]) for c in ran.line("probe")["calls"] if c["call"] == "reformulate"]
    assert reformulate.count(("en", False)) == 1 and ("en", True) in reformulate, reformulate


def test_the_first_forced_try_waits_out_a_cooldown_the_case_runs_left(
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    script = Script(fake, stage_domain.cases)
    [last] = [case for _, case in stage_domain.cases if case.id == PROBE_CASES[-1][1]]
    last_question = last.questions[-1]

    def route(body: dict[str, Any]) -> Behavior:
        """The last probe case's last route call gets a 429 and the entry cools for 1 s."""
        asked = json.loads(body["messages"][-1]["content"])["question"]
        return "rate_limited_briefly" if asked == last_question else script._route(body)

    fake.respond("RouteResult", route)
    ran = probe(ingested, fake, tmp_path, stage_domain, "--stage", "route", "--entry", ROUTE_ENTRY)
    assert ran.code == 0, ran.output
    calls = ran.line("probe")["calls"]
    # The only failed call is the case's own: the first forced try (reformulate, in English) waited the
    # cooldown out instead of being skipped by it, and answered valid.
    failed = [(c["call"], c["lang"]) for c in calls if not c["valid"]]
    assert failed == [("route", last.lang)], calls
    assert ("reformulate", "en") in [(c["call"], c["lang"]) for c in calls if c["valid"]]
    assert "FAIL rate_limited" in ran.output


def test_the_sources_checked_before_any_call_cover_the_stages_datasets_and_the_probe_cases() -> None:
    probe_datasets = {name for name, _ in PROBE_CASES}
    for stage, datasets in STAGE_DATASETS.items():
        assert set(checked_datasets(stage)) == set(datasets) | probe_datasets, stage
    assert "multi_turn" in checked_datasets("judge")  # a dataset the judge stage doesn't run


def test_the_fake_embedder_outside_a_local_run_refuses_the_probe(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    """`EMBEDDER=fake` outside `APP_ENV=local` is a `ConfigError`, which `finish` reports as a refusal."""
    ran = run_command(
        db, fake, tmp_path, stage_domain, "--version", "1", "--stage", "route", "--entry", ROUTE_ENTRY,
        module=PROBE_MODULE, env={"APP_ENV": "production"},
    )  # fmt: skip
    assert ran.code == 1, ran.output
    assert "rag-evals probe: refusing to run: EMBEDDER=fake is accepted only with APP_ENV=local" in ran.output
    assert fake.requests == []


def test_a_source_a_probe_dataset_expects_missing_from_the_version_refuses_the_probe_before_any_model_call(
    db: str, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    source = tmp_path / "corpus"
    shutil.copytree(FIXTURE_CORPUS, source)
    (source / "narrativa-pt.md").unlink()  # the second probe case's, not the first's
    Script(fake, stage_domain.cases)
    version = ingest(db, tmp_path, source)
    ran = run_command(
        db, fake, tmp_path, stage_domain, "--version", str(version),
        "--stage", "route", "--entry", ROUTE_ENTRY, module=PROBE_MODULE,
    )  # fmt: skip
    assert ran.code == 1, ran.output
    assert "probe_refused" in ran.output and "(narrativa-pt)" in ran.output
    assert fake.requests == []


def test_a_paid_entry_is_probed_as_paid_under_the_run_budget(
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    Script(fake, stage_domain.cases)
    ran = probe(
        ingested, fake, tmp_path, stage_domain, "--stage", "answer", "--entry", f"openrouter/{PAID_ANSWER}"
    )
    assert ran.code == 0, ran.output
    assert ran.line("probe")["passed"] is True
    assert {m for m in fake.models_called() if m.startswith("test/answer")} == {PAID_ANSWER}


def test_a_paid_entry_the_run_budget_cant_cover_is_never_called_and_the_probe_stops(
    ingested: Ingested, fake: FakeOpenRouter, tmp_path: Path, stage_domain: StageDomain
) -> None:
    Script(fake, stage_domain.cases)
    ran = run_command(
        ingested.url, fake, tmp_path, stage_domain, "--version", str(ingested.version), "--stage", "answer",
        "--entry", f"openrouter/{PAID_ANSWER}", module=PROBE_MODULE, evals={"run_budget_usd": 0.0},
    )  # fmt: skip
    assert ran.code == 1, ran.output
    assert PAID_ANSWER not in fake.models_called()
    assert "probe: stopped" in ran.output and ran.line("probe")["passed"] is False


def _asked(*calls: tuple[str, str, Outcome]) -> list[tuple[ProbeCall, CallRecord]]:
    """(call, lang, outcome) triples as the probe keeps them."""
    return [
        (
            ProbeCall(
                call=call, lang=lang, answered=outcome == OK, valid=outcome == OK, tokens_out=1, seconds=0.5
            ),
            CallRecord(
                entry="route:test/x",
                call=call,
                outcome=outcome,
                tokens_out=1,
                seconds=0.5,
            ),
        )
        for call, lang, outcome in calls
    ]


def _every_route_call_valid() -> list[tuple[str, str, Outcome]]:
    return [(kind, lang, OK) for lang in LANGUAGES for kind in sorted(ROUTE_CALLS)]


def test_a_probe_passes_with_a_few_failed_calls_when_every_call_answered_valid_in_each_language() -> None:
    # LLD "Configuration", production chains: a few failed calls don't fail a probe.
    calls: list[tuple[str, str, Outcome]] = [
        *_every_route_call_valid(),
        *_every_route_call_valid(),
        ("route", "en", "timeout"),
    ]
    assert 1 / len(calls) <= PROBE_FAILURE_MAX
    assert probe_problems(_asked(*calls), "route", LANGUAGES) == []


def test_a_probe_fails_when_more_than_the_allowed_share_of_calls_failed() -> None:
    calls: list[tuple[str, str, Outcome]] = [
        *_every_route_call_valid(),
        ("route", "en", "rate_limited"),
        ("route", "pt", "rate_limited"),
    ]
    assert 2 / len(calls) > PROBE_FAILURE_MAX
    problems = probe_problems(_asked(*calls), "route", LANGUAGES)
    assert problems == [
        f"2 of {len(calls)} calls failed (at most {PROBE_FAILURE_MAX:.0%}): route (en): rate_limited; "
        "route (pt): rate_limited"
    ]


def test_a_probe_fails_when_a_call_never_answered_valid_in_a_language() -> None:
    # Few failures overall, but reformulate never answered valid in Portuguese.
    calls = [c for c in _every_route_call_valid() * 4 if c[:2] != ("reformulate", "pt")]
    calls.append(("reformulate", "pt", "schema_miss"))
    assert probe_problems(_asked(*calls), "route", LANGUAGES) == ["reformulate never answered valid in pt"]
