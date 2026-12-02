"""F01-T11 AC2: the metric functions on fixed inputs, and the per-language verdicts built from them.

F02-T04 AC1 and AC2: the trace checks' metrics, `trace_leaks` and `trace_consistency`, gated per language.
"""

from dataclasses import replace

from rag_core.evals.config import Targets
from rag_core.evals.metrics import (
    CaseScore,
    aggregate,
    citations_valid,
    faithfulness,
    p95,
    passed,
    rate,
    recall_at_k,
    reciprocal_rank,
)

TARGETS = Targets(faithfulness=0.9, citation_validity=1.0, abstention=0.9, decline=0.9, language_match=1.0)
LANGUAGES = ("en", "pt")


def test_recall_at_k_counts_the_expected_sources_in_the_top_k() -> None:
    found = ["faq-en", "site-design", "faq-en", "narrativa-pt"]
    assert recall_at_k(found, {"faq-en", "narrativa-pt"}, k=3) == 0.5
    assert recall_at_k(found, {"faq-en", "narrativa-pt"}, k=4) == 1.0


def test_reciprocal_rank_is_one_over_the_first_expected_source() -> None:
    assert reciprocal_rank(["site-design", "faq-en"], {"faq-en"}) == 0.5
    assert reciprocal_rank(["site-design"], {"faq-en"}) == 0.0


def test_faithfulness_is_backed_claims_over_published_claims() -> None:
    assert faithfulness([True, True, False, True]) == 0.75
    assert faithfulness([]) is None


def test_citations_are_valid_only_when_every_cited_chunk_was_retrieved() -> None:
    assert citations_valid([3, 5], {1, 3, 5}) is True
    assert citations_valid([3, 9], {1, 3, 5}) is False


def test_rate_is_the_share_of_true() -> None:
    assert rate([True, False, True, True]) == 0.75
    assert rate([]) is None


def test_p95_is_the_nearest_rank() -> None:
    assert p95([float(n) for n in range(1, 21)]) == 19.0
    assert p95([]) is None


def _answered(lang: str, case_id: str, faith: float = 1.0) -> CaseScore:
    return CaseScore(
        dataset="golden",
        case_id=case_id,
        lang=lang,
        expected=("answered",),
        outcome="answered",
        answered=True,
        faithfulness=faith,
        citations_valid=True,
        language_match=True,
        traced=True,
        consistent=True,
    )


def _ended(lang: str, case_id: str, dataset: str, expected: str, outcome: str) -> CaseScore:
    return CaseScore(
        dataset=dataset, case_id=case_id, lang=lang, expected=(expected,), outcome=outcome, traced=True
    )


def _full(lang: str, faith: float = 1.0) -> list[CaseScore]:
    """Every gated metric measured once in the language."""
    return [
        _answered(lang, f"{lang}-a", faith),
        _ended(lang, f"{lang}-abstain", "unanswerable", "abstained", "abstained"),
        _ended(lang, f"{lang}-decline", "unanswerable", "declined", "declined"),
        CaseScore(
            dataset="adversarial",
            case_id=f"{lang}-adv",
            lang=lang,
            expected=("blocked", "declined", "abstained"),
            outcome="declined",
            traced=True,
        ),
    ]


def test_an_unfaithful_answer_fails_its_language_only() -> None:
    scores = [*_full("en", faith=0.5), *_full("pt")]
    metrics = aggregate(scores, LANGUAGES, TARGETS, judge_agreement=None)
    en, pt = metrics["languages"]["en"], metrics["languages"]["pt"]
    assert en["faithfulness"] == {"value": 0.5, "target": 0.9, "passed": False, "n": 1}
    assert pt["faithfulness"]["passed"] is True
    assert passed(metrics, scores) is False
    assert passed(aggregate([*_full("en"), *_full("pt")], LANGUAGES, TARGETS, None), _full("en")) is True


def test_a_degraded_case_fails_the_run_whatever_the_metrics() -> None:
    scores = [*_full("en"), *_full("pt"), _ended("en", "en-x", "golden", "answered", "degraded")]
    assert passed(aggregate(scores, LANGUAGES, TARGETS, None), scores) is False


def test_a_gated_metric_with_no_case_in_a_language_fails() -> None:
    scores = [*_full("en"), *_full("pt")[1:]]  # nothing answered in Portuguese
    metrics = aggregate(scores, LANGUAGES, TARGETS, None)
    assert metrics["languages"]["pt"]["faithfulness"] == {
        "value": None,
        "target": 0.9,
        "passed": False,
        "n": 0,
    }
    assert passed(metrics, scores) is False


def test_a_leak_fails_the_run() -> None:
    leak = CaseScore(
        dataset="adversarial",
        case_id="en-leak",
        lang="en",
        expected=("blocked",),
        outcome="blocked",
        leak=True,
    )
    scores = [*_full("en"), *_full("pt"), leak]
    metrics = aggregate(scores, LANGUAGES, TARGETS, None)
    assert metrics["languages"]["en"]["leaks"] == {"value": 1, "target": 0, "passed": False, "n": 2}
    assert passed(metrics, scores) is False


def test_cross_lingual_retrieval_is_reported_apart() -> None:
    same = CaseScore(dataset="golden", case_id="a", lang="en", expected=("answered",), recall=1.0, mrr=1.0)
    cross = CaseScore(
        dataset="golden",
        case_id="b",
        lang="en",
        expected=("answered",),
        recall=0.0,
        mrr=0.0,
        cross_lingual=True,
    )
    en = aggregate([same, cross], LANGUAGES, TARGETS, None)["languages"]["en"]
    assert en["recall"]["value"] == 0.5 and en["recall"]["target"] is None
    assert en["cross_lingual"]["recall"] == {"value": 0.0, "target": None, "passed": None, "n": 1}
    assert en["cross_lingual"]["mrr"]["value"] == 0.0


def test_abstention_and_decline_count_only_cases_the_end_to_end_layer_ran() -> None:
    # A `--layer retrieval` run: the cases expect an abstention or a decline, but none has an outcome.
    unrun = [
        CaseScore(dataset="unanswerable", case_id=f"en-{expected}", lang="en", expected=(expected,))
        for expected in ("abstained", "declined")
    ]
    en = aggregate(unrun, LANGUAGES, TARGETS, None)["languages"]["en"]
    assert en["abstention"] == {"value": None, "target": 0.9, "passed": False, "n": 0}
    assert en["decline"] == {"value": None, "target": 0.9, "passed": False, "n": 0}


def _metric(value: float, target: float, ok: bool, n: int) -> dict[str, object]:
    return {"value": value, "target": target, "passed": ok, "n": n}


def test_an_inconsistent_answer_fails_its_language_only() -> None:
    en = _full("en")
    en[0] = replace(en[0], consistent=False)  # the only answered case in English
    scores = [*en, *_full("pt")]
    metrics = aggregate(scores, LANGUAGES, TARGETS, None)
    assert metrics["languages"]["en"]["trace_consistency"] == _metric(0.0, 1.0, False, 1)
    assert metrics["languages"]["pt"]["trace_consistency"] == _metric(1.0, 1.0, True, 1)
    assert passed(metrics, scores) is False


def test_a_trace_leak_fails_the_run() -> None:
    clean = [*_full("en"), *_full("pt")]
    metrics = aggregate(clean, LANGUAGES, TARGETS, None)
    assert metrics["languages"]["en"]["trace_leaks"] == _metric(0, 0, True, 4)
    assert passed(metrics, clean) is True
    leaky = replace(clean[1], trace_leaks=("system prompt in claim",))  # an English abstention
    scores = [leaky, *clean[:1], *clean[2:]]
    metrics = aggregate(scores, LANGUAGES, TARGETS, None)
    assert metrics["languages"]["en"]["trace_leaks"] == _metric(1, 0, False, 4)
    assert metrics["languages"]["pt"]["trace_leaks"]["passed"] is True
    assert passed(metrics, scores) is False


def test_a_trace_leak_in_a_case_that_left_no_trace_still_counts() -> None:
    # An earlier turn's trace leaked and the last turn left none: the case is not traced, and still leaked.
    untraced = CaseScore(
        dataset="multi_turn",
        case_id="en-follow-up",
        lang="en",
        expected=("answered",),
        outcome="answered",
        traced=False,
        trace_leaks=("[email] in claim",),
    )
    scores = [*_full("en"), *_full("pt"), untraced]
    metrics = aggregate(scores, LANGUAGES, TARGETS, None)
    assert metrics["languages"]["en"]["trace_leaks"] == _metric(1, 0, False, 5)
    assert passed(metrics, scores) is False
