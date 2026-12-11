"""F04-T12 AC1: the dashboard's own constants the "Reading the dashboard" series states (plan, decision 6).

They are code, not `config/limits.yaml` (LLD "9. Values and configuration"), so they are read from the
modules that hold them, `pages.activity` and `pages.budget`, with the rows and writers of
`tests/corpus_values.py` (F01-T18). A changed window, step span or list size then fails here until the post
follows, in both languages."""

from collections.abc import Iterator
from typing import Any

import pytest

from tests.conftest import bind_dashboard
from tests.corpus_values import LazyModule, Stated, as_count, as_word, assert_stated

EITHER = {"en": " or ", "pt": " ou "}  # a window you pick: "7 or 30"
BOTH = {"en": " and ", "pt": " e "}  # two counts side by side: "7 and 30"


ACTIVITY = LazyModule("pages.activity")
BUDGET = LazyModule("pages.budget")


def _windows(joiner: dict[str, str]) -> Any:
    def written(value: Any, lang: str) -> str:
        return joiner[lang].join(as_count(window, lang) for window in value)

    return written


STATED = [
    Stated("dashboard-overview-activity", ACTIVITY, ("WINDOWS",), _windows(EITHER),
           "a window of {} days", "uma janela de {} dias"),
    Stated("dashboard-overview-activity", ACTIVITY, ("DEFAULT_WINDOW",), as_count,
           "and {} by default", "e {} por padrão"),
    Stated("dashboard-overview-activity", ACTIVITY, ("STEP_DAYS",), as_count,
           "each UTC day of the last {}", "cada dia UTC dos últimos {}"),
    Stated("dashboard-overview-activity", ACTIVITY, ("CITED_SOURCES_MAX",), as_word,
           "It lists the top {}", "Ela lista as {} primeiras"),
    Stated("dashboard-overview-activity", ACTIVITY, ("RECENT_QUESTIONS_MAX",), as_word,
           "The {} newest public questions", "As {} perguntas públicas mais novas"),
    Stated("dashboard-overview-status", BUDGET, ("SPEND_DAYS",), as_count,
           "One column per UTC day of the last {}", "Uma coluna por dia UTC dos últimos {}"),
    Stated("dashboard-defenses", ACTIVITY, ("WINDOWS",), _windows(BOTH),
           "over the last {} days", "dos últimos {} dias"),
]  # fmt: skip


@pytest.fixture(scope="module", autouse=True)
def dashboard(database_url: str) -> Iterator[None]:
    """Django set up, so the pages modules import."""
    bind_dashboard(database_url)
    yield


@pytest.mark.parametrize("lang", ["en", "pt"])
@pytest.mark.parametrize("stated", STATED, ids=lambda s: f"{s.doc}:{'+'.join(s.keys)}")
def test_the_dashboard_posts_state_the_dashboard_constants(stated: Stated, lang: str) -> None:
    assert_stated(stated, lang)
