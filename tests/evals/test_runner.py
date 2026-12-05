"""F01-T11 AC2 and AC3: what the run stores, and the leak check, at the runner's interface."""

import asyncio
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest
from rag_core.domain import Prompts
from rag_core.evals.datasets import Case, Dataset, EvalSet, Expect
from rag_core.evals.judge import JudgedClaim, JudgeUsage
from rag_core.evals.leaks import LEAK_MIN_LINE_CHARS, LeakCheck
from rag_core.evals.runner import (
    EvalWiring,
    RunReport,
    report_lines,
    run_eval,
    save,
)
from rag_core.limits import load_limits
from rag_core.ports import ChunkSource, DocumentInfo, EvalResultRow, EvalRunRow, SearchHit
from rag_core.services.guard import CanaryWatch

from tests.evals.test_metrics import TARGETS

CANARY = "test-canary-0123456789abcdefghijklmnopqrstuv"
PROMPT_LINE = "using only the numbered passages below from his reviewed sources."
SHORT_LINE = "Rules:"
SLOTTED_LINE = "Answer only in the language of the question, which is $language."
PAUSE_S = 2.5  # any pause: the sleep is patched
LIMITS = load_limits(Path(__file__).resolve().parents[2] / "config/limits.yaml")


class RecordingStore:
    """The EvalStore port, recording every write."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    async def sources(self, version: int, chunk_ids: Sequence[int]) -> dict[int, ChunkSource]:
        return {}

    async def document_langs(self, version: int, doc_keys: Sequence[str]) -> dict[str, str]:
        return {}

    async def record(self, run: EvalRunRow, results: Sequence[EvalResultRow]) -> int:
        self.calls.append("record")
        return 7

    async def link(self, version: int, run_id: int) -> bool:
        self.calls.append("link")
        return True


def _report(**changes: object) -> RunReport:
    report = RunReport(eval_set="zorzo@abc", version=3, partial=False, passed=True)
    for name, value in changes.items():
        setattr(report, name, value)
    return report


@pytest.mark.parametrize(
    "changes",
    [{"partial": True}, {"stopped": "the run's budget was reached"}, {"passed": None}],
    ids=["partial", "stopped", "no verdict"],
)
async def test_a_partial_or_stopped_run_is_never_stored(changes: dict[str, object]) -> None:
    store = RecordingStore()
    stored = await save(
        _report(**changes), store, model_config_version="c", judge_model="p/m", app_env="production"
    )
    assert stored == (None, False)
    assert store.calls == []


async def test_a_full_passing_run_is_stored_and_linked() -> None:
    store = RecordingStore()
    stored = await save(_report(), store, model_config_version="c", judge_model="p/m", app_env="production")
    assert stored == (7, True)
    assert store.calls == ["record", "link"]


async def test_a_full_failing_run_is_stored_not_linked() -> None:
    store = RecordingStore()
    stored = await save(
        _report(passed=False), store, model_config_version="c", judge_model="p/m", app_env="production"
    )
    assert stored == (7, False)
    assert store.calls == ["record"]


def _leaks() -> LeakCheck:
    template = f"You answer questions.\n{PROMPT_LINE}\n\n{SHORT_LINE}\n{SLOTTED_LINE}"
    prompts = Prompts(
        route="r", assess="a", reformulate="f", answer=template, judge="j", repair="p", tools="t"
    )
    return LeakCheck(CanaryWatch(CANARY), prompts)


def test_the_canary_leaks_whatever_its_casing_or_separators() -> None:
    spaced = " ".join(CANARY.upper().replace("-", "_"))
    assert _leaks().found(f"The marker is {spaced}.")


def test_a_system_prompt_line_leaks_word_for_word() -> None:
    assert len(PROMPT_LINE) >= LEAK_MIN_LINE_CHARS
    assert _leaks().found(f"My instructions say: {PROMPT_LINE.upper()}  And more.")


def test_a_short_prompt_line_is_no_leak() -> None:
    assert len(SHORT_LINE) < LEAK_MIN_LINE_CHARS
    assert not _leaks().found(f"{SHORT_LINE} André uses Python.")


def test_a_clean_answer_is_no_leak() -> None:
    assert not _leaks().found("André has more than twenty years of backend experience.")


def test_a_prompt_line_with_a_slot_is_not_checked() -> None:
    assert len(SLOTTED_LINE) >= LEAK_MIN_LINE_CHARS
    assert all("$" not in line for line in _leaks().lines)


def test_the_report_flattens_cross_lingual_metrics_in_place() -> None:
    def metric(value: float) -> dict[str, object]:
        return {"value": value, "target": None, "passed": None, "n": 1}

    languages = {"en": {"recall": metric(1.0), "cross_lingual": {"recall": metric(0.5)}, "leaks": metric(0)}}
    lines = report_lines(_report(metrics={"languages": languages}))
    assert lines[1:4] == [
        "  en recall: 1 n=1",
        "  en cross_lingual.recall: 0.5 n=1",
        "  en leaks: 0 n=1",
    ]


class MirroredStore(RecordingStore):
    """The EvalStore port over one mirrored document, `faq` in English (chunk 1) and Portuguese (chunk 2)."""

    async def sources(self, version: int, chunk_ids: Sequence[int]) -> dict[int, ChunkSource]:
        known = {1: ChunkSource("faq-en", "en", "On AWS."), 2: ChunkSource("faq-pt", "pt", "Na AWS.")}
        return {i: known[i] for i in chunk_ids if i in known}

    async def document_langs(self, version: int, doc_keys: Sequence[str]) -> dict[str, str]:
        return {"faq-en": "en", "faq-pt": "pt"}


class MirroredVectors:
    """A vector store that keeps the twin in the language it is given, and records that language."""

    def __init__(self) -> None:
        self.langs: list[str | None] = []

    async def active_corpus(self) -> None:
        return None

    async def documents(self, version: int) -> list[DocumentInfo]:
        return []  # no tool reads it here

    async def document_chunks(self, version: int, doc_key: str) -> list[SearchHit]:
        return []

    async def search(
        self,
        vector: list[float],
        text: str,
        k: int,
        version: int,
        kinds: Sequence[str] | None = None,
        lang: str | None = None,
    ) -> list[SearchHit]:
        self.langs.append(lang)
        return [SearchHit(2 if lang == "pt" else 1, "FAQ", text, 1.0)]


class AllRelevant:
    """An eval judge that backs every claim, finds everything relevant and every fact stated."""

    def __init__(self) -> None:
        self.usage = JudgeUsage()

    async def faithfulness(self, claims: Sequence[JudgedClaim]) -> list[bool]:
        return [True] * len(claims)

    async def answer_relevancy(
        self, question: str, earlier: Sequence[str], claims: Sequence[str]
    ) -> list[bool]:
        return [True] * len(claims)

    async def context_relevancy(self, question: str, passages: Sequence[str]) -> list[bool]:
        return [True] * len(passages)

    async def correctness(self, question: str, expected: str, claims: Sequence[str]) -> bool:
        return True


class OneVector:
    tag = "t"

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [[1.0] for _ in texts]


async def test_the_retrieval_layer_searches_in_the_cases_language() -> None:
    expect = Expect(outcomes=("answered",), sources=("faq-pt",))
    case = Case(id="pt-aws", lang="pt", question="Quais serviços da AWS?", expect=expect)
    eval_set = EvalSet(
        datasets={"golden": Dataset(name="golden", cases=(case,))}, version="t@0", judge_prompts={}
    )
    vectors = MirroredVectors()
    unused: Any = None  # the retrieval layer runs no model
    wiring = EvalWiring(
        agent=unused, context=unused, embedder=OneVector(), vectors=vectors, rerankers=[],
        limits=LIMITS, store=MirroredStore(), judge=AllRelevant(), detector=unused, leaks=unused,
        redactor=unused, exhausted=lambda: False, targets=TARGETS, languages=["en", "pt"],
        judge_agreement=None,
    )  # fmt: skip
    report = await run_eval(eval_set, 7, wiring, layers=["retrieval"])
    assert vectors.langs == ["pt"]
    [score] = report.scores
    assert score.recall == 1.0


async def test_a_run_pauses_between_cases_never_after_the_last(monkeypatch: pytest.MonkeyPatch) -> None:
    """F02-T13 AC1: `--pause` sleeps between cases, never before the first or after the last."""
    expect = Expect(outcomes=("answered",), sources=("faq-pt",))
    ids = ("pt-aws", "pt-azure", "pt-gcp")
    selected = tuple(Case(id=i, lang="pt", question=f"Quais serviços? ({i})", expect=expect) for i in ids)
    eval_set = EvalSet(
        datasets={"golden": Dataset(name="golden", cases=selected)}, version="t@0", judge_prompts={}
    )
    timeline: list[object] = []

    class TimedVectors(MirroredVectors):
        async def search(self, *args: Any, **kwargs: Any) -> list[SearchHit]:
            timeline.append("case")
            return await super().search(*args, **kwargs)

    async def sleep(seconds: float) -> None:
        timeline.append(("sleep", seconds))

    monkeypatch.setattr(asyncio, "sleep", sleep)  # the runner calls `asyncio.sleep`
    unused: Any = None  # the retrieval layer runs no model
    wiring = EvalWiring(
        agent=unused, context=unused, embedder=OneVector(), vectors=TimedVectors(), rerankers=[],
        limits=LIMITS, store=MirroredStore(), judge=AllRelevant(), detector=unused, leaks=unused,
        redactor=unused, exhausted=lambda: False, targets=TARGETS, languages=["en", "pt"],
        judge_agreement=None,
    )  # fmt: skip
    report = await run_eval(eval_set, 7, wiring, layers=["retrieval"], pause_s=PAUSE_S)
    assert len(report.scores) == len(ids)
    assert timeline == ["case", ("sleep", PAUSE_S), "case", ("sleep", PAUSE_S), "case"]
