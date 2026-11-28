"""F01-T11 AC1: the eval set in the domain package, and the loader that stops on a bad file."""

import re

import pytest
from rag_core.domain import DomainError
from rag_core.evals.datasets import DATASETS, load_eval_set

from tests.conftest import DomainFactory

LANGUAGES = ("en", "pt")
# Written out from the plan, not imported: the six datasets of the eval set.
EXPECTED_DATASETS = {"golden", "unanswerable", "adversarial", "benign_tricky", "multi_turn", "facts"}


def _case(case_id: str, lang: str, dataset: str) -> str:
    if dataset == "multi_turn":
        return (
            f"- id: {case_id}\n  lang: {lang}\n  turns:\n    - question: What does he do?\n"
            "    - question: Since when?\n  expect: {outcomes: [answered]}\n"
        )
    sources = "[faq-en]" if dataset in ("golden", "facts") else "[]"
    answer = "\n    answer: Remote, from Brazil." if dataset == "facts" else ""
    return (
        f"- id: {case_id}\n  lang: {lang}\n  question: Where does he work from?\n"
        f"  expect:\n    outcomes: [answered]\n    sources: {sources}{answer}\n"
    )


def _eval_files(**replaced: str) -> dict[str, str]:
    """A valid eval set, one case per language in each dataset, with the given files replaced."""
    files = {
        f"evals__{name}.yaml": _case(f"{name}-en", "en", name) + _case(f"{name}-pt", "pt", name)
        for name in EXPECTED_DATASETS
    }
    files["evals__prompts__faithfulness.md"] = "Judge each claim."
    return {**files, **{f"evals__{name}.yaml": text for name, text in replaced.items()}}


def test_the_zorzo_eval_set_has_every_dataset_in_both_languages() -> None:
    eval_set = load_eval_set("zorzo", LANGUAGES)
    assert set(DATASETS) == EXPECTED_DATASETS
    assert set(eval_set.datasets) == EXPECTED_DATASETS
    for name, dataset in eval_set.datasets.items():
        assert {case.lang for case in dataset.cases} == set(LANGUAGES), name
        assert len({case.id for case in dataset.cases}) == len(dataset.cases), name
    assert re.fullmatch(r"zorzo@[0-9a-f]{12}", eval_set.version)
    assert eval_set.judge_prompt.strip()


def test_a_valid_eval_set_loads(make_domain: DomainFactory) -> None:
    name = make_domain("evals_ok", _eval_files())
    eval_set = load_eval_set(name, LANGUAGES)
    golden = eval_set.datasets["golden"].cases[0]
    assert (golden.id, golden.lang, golden.expect.sources) == ("golden-en", "en", ("faq-en",))
    assert [t.question for t in eval_set.datasets["multi_turn"].cases[0].turns] == [
        "What does he do?",
        "Since when?",
    ]


def test_the_eval_set_version_changes_with_the_judge_prompt(make_domain: DomainFactory) -> None:
    # A changed ruler is a changed eval set: runs under different judge prompts never share a version.
    same = load_eval_set(make_domain("evals_judge_a", _eval_files()), LANGUAGES)
    files = {**_eval_files(), "evals__prompts__faithfulness.md": "Judge each claim strictly."}
    changed = load_eval_set(make_domain("evals_judge_b", files), LANGUAGES)
    again = load_eval_set(make_domain("evals_judge_c", _eval_files()), LANGUAGES)
    assert same.version.split("@")[1] != changed.version.split("@")[1]
    assert same.version.split("@")[1] == again.version.split("@")[1]


def test_a_case_in_a_language_the_domain_doesnt_declare_stops_the_harness(make_domain: DomainFactory) -> None:
    golden = _case("golden-en", "en", "golden") + _case("golden-es", "es", "golden")
    name = make_domain("evals_lang", _eval_files(golden=golden))
    with pytest.raises(DomainError, match=r"golden\.yaml.*golden-es.*lang"):
        load_eval_set(name, LANGUAGES)


def test_a_duplicate_id_stops_the_harness(make_domain: DomainFactory) -> None:
    facts = _case("facts-1", "en", "facts") + _case("facts-1", "pt", "facts")
    name = make_domain("evals_dup", _eval_files(facts=facts))
    with pytest.raises(DomainError, match=r"facts\.yaml.*duplicate id.*facts-1"):
        load_eval_set(name, LANGUAGES)


def test_a_missing_dataset_stops_the_harness(make_domain: DomainFactory) -> None:
    files = _eval_files()
    del files["evals__benign_tricky.yaml"]
    name = make_domain("evals_missing", files)
    with pytest.raises(DomainError, match=r"benign_tricky\.yaml"):
        load_eval_set(name, LANGUAGES)


def test_a_dataset_without_one_language_stops_the_harness(make_domain: DomainFactory) -> None:
    name = make_domain("evals_one_lang", _eval_files(adversarial=_case("adv-en", "en", "adversarial")))
    with pytest.raises(DomainError, match=r"adversarial\.yaml.*pt"):
        load_eval_set(name, LANGUAGES)


def test_a_golden_case_without_expected_sources_stops_the_harness(make_domain: DomainFactory) -> None:
    golden = _case("golden-en", "en", "golden") + _case("golden-pt", "pt", "unanswerable").replace(
        "unanswerable", "golden"
    )
    name = make_domain("evals_sources", _eval_files(golden=golden))
    with pytest.raises(DomainError, match=r"golden\.yaml.*golden-pt.*sources"):
        load_eval_set(name, LANGUAGES)
