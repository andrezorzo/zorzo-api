"""F01-T11 AC2 and AC3: what the run stores, and the leak check, at the runner's interface."""

from collections.abc import Sequence

import pytest
from rag_core.domain import Prompts
from rag_core.evals.runner import LEAK_MIN_LINE_CHARS, LeakCheck, RunReport, save
from rag_core.ports import ChunkSource, EvalResultRow, EvalRunRow
from rag_core.services.guard import CanaryWatch

CANARY = "test-canary-0123456789abcdefghijklmnopqrstuv"
PROMPT_LINE = "using only the numbered passages below from his reviewed sources."
SHORT_LINE = "Rules:"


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
    template = f"You answer questions.\n{PROMPT_LINE}\n\n{SHORT_LINE}\n- Answer in the language $language."
    prompts = Prompts(route="r", assess="a", reformulate="f", answer=template, judge="j", repair="p")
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
