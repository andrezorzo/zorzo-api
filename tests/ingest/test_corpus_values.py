"""F01-T18 AC2: a rule value the zorzo site documents state is held to its owner in `config/limits.yaml` or
`config/evals.yaml` (LLD "Configuration", "Domain values"), so a changed value fails here until the corpus
follows. The table is written out by hand: a number added to the corpus later needs a row (accepted gap,
F01-T18 plan)."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from pydantic import BaseModel
from rag_core.evals.config import load_eval_config
from rag_core.limits import load_limits

from tests.conftest import ROOT

CORPUS = ROOT / "domains" / "zorzo" / "src" / "domain_zorzo" / "corpus"
LIMITS = load_limits(ROOT / "config" / "limits.yaml")
EVAL_TARGETS = load_eval_config(ROOT / "config" / "evals.yaml").targets
SECONDS_PER_MINUTE = 60
SECONDS_PER_DAY = 86_400
PERCENT = 100
DECIMALS = 2  # the documents write ratios and dollars with two decimals
EXACT = 1e-9  # float noise allowed when a value is converted to the unit the documents use
ALL = 1.0  # a rate met by every case
EVERY = {"en": "every", "pt": "todas as"}  # how the documents write a rate of `ALL`


def _whole(number: float) -> int:
    """The number as the documents write it, whole; a value they can't state exactly fails rather than
    rounding into a sentence that still matches."""
    whole = round(number)
    assert abs(number - whole) < EXACT, f"{number} is not whole, so no document can state it as written"
    return whole


def _count(value: Any, lang: str) -> str:
    return str(_whole(float(value)))


def _minutes(value: Any, lang: str) -> str:
    return str(_whole(float(value) / SECONDS_PER_MINUTE))


def _days(value: Any, lang: str) -> str:
    return str(_whole(float(value) / SECONDS_PER_DAY))


def _decimal(value: Any, lang: str) -> str:
    text = f"{float(value):.{DECIMALS}f}"
    assert float(text) == float(value), f"{value} needs more than {DECIMALS} decimals"
    return text.replace(".", ",") if lang == "pt" else text


def _percent(value: Any, lang: str) -> str:
    return str(_whole(float(value) * PERCENT))


def _every(value: Any, lang: str) -> str:
    """A rate the documents state as "every": only a target of one is written that way."""
    assert float(value) == ALL, f"{value} is not {ALL}, so no document can state it as every one"
    return EVERY[lang]


@dataclass(frozen=True)
class Stated:
    """A value a site document states: its document (without the language), its owner's keys (all equal),
    how the owner's value is written, and the sentence in each language with `{}` where the value goes."""

    doc: str
    owner: BaseModel
    keys: tuple[str, ...]
    written: Callable[[Any, str], str]
    en: str
    pt: str


STATED = [
    Stated("site-defenses", LIMITS, ("rate_ip_burst", "rate_session_burst"), _count,
           "a burst of {} questions", "uma rajada de {} perguntas"),
    Stated("site-defenses", LIMITS, ("rate_ip_window",), _minutes,
           "questions per {} minutes", "perguntas a cada {} minutos"),
    Stated("site-defenses", LIMITS, ("rate_ip_daily", "rate_session_daily"), _count,
           "and {} per day", "e {} por dia"),
    Stated("site-defenses", LIMITS, ("daily_budget_usd",), _decimal,
           "daily budget (US${} a day", "orçamento diário (US${} por dia"),
    Stated("site-pipeline", LIMITS, ("request_deadline",), _count,
           "a {}-second limit", "um limite de {} segundos"),
    Stated("site-pipeline", LIMITS, ("max_question_chars",), _count,
           "capped at {} characters", "limitadas a {} caracteres"),
    Stated("site-pipeline", LIMITS, ("retrieval_top_k",), _count,
           "and keeps {}", "e fica com {}"),
    Stated("site-pipeline", LIMITS, ("session_ttl",), _minutes,
           "starts over after {} minutes idle", "recomeça depois de {} minutos parada"),
    Stated("site-privacy", LIMITS, ("session_ttl",), _minutes,
           "| Until {} minutes idle |", "| Até {} minutos sem uso |"),
    Stated("site-privacy", LIMITS, ("retention_public_traces",), _days,
           "(redacted) | {} days |", "(com dados removidos) | {} dias |"),
    Stated("site-privacy", LIMITS, ("retention_questions",), _days,
           "(scrubbed) | {} days |", "(com limpeza) | {} dias |"),
    Stated("site-privacy", LIMITS, ("retention_defense_events",), _days,
           "(blocked requests) | {} days |", "(requisições bloqueadas) | {} dias |"),
    Stated("site-privacy", LIMITS, ("retention_logs",), _days,
           "| Infrastructure logs | {} days |", "| Logs de infraestrutura | {} dias |"),
    Stated("site-privacy", LIMITS, ("cache_ttl",), _days,
           "| Answer cache | {} days |", "| Cache de respostas | {} dias |"),
    Stated("site-privacy", LIMITS, ("retention_retired_versions",), _days,
           "| Retired corpus versions | {} days |", "| Versões antigas do corpus | {} dias |"),
    Stated("site-verification", LIMITS, ("cache_similarity",), _decimal,
           "cosine similarity of {} or more", "similaridade de cosseno de {} ou mais"),
    Stated("site-verification", LIMITS, ("cache_ttl",), _days,
           "Entries expire after {} days", "entradas expiram em {} dias"),
    Stated("site-evals", LIMITS, ("chunk_tokens",), _count,
           "chunks of about {} tokens", "chunks de cerca de {} tokens"),
    Stated("site-evals", EVAL_TARGETS, ("faithfulness",), _decimal,
           "faithfulness of at least {}", "fidelidade de pelo menos {}"),
    Stated("site-evals", EVAL_TARGETS, ("citation_validity",), _every,
           "{} citation valid", "{} citações válidas"),
    Stated("site-evals", EVAL_TARGETS, ("abstention",), _percent,
           "abstention on at least {}%", "abstenção em pelo menos {}%"),
]  # fmt: skip


def _document(doc: str, lang: str) -> str:
    """The document's text with its line breaks and runs of spaces read as one space."""
    return re.sub(r"\s+", " ", (CORPUS / f"{doc}-{lang}.md").read_text())


@pytest.mark.parametrize("lang", ["en", "pt"])
@pytest.mark.parametrize("stated", STATED, ids=lambda s: f"{s.doc}:{'+'.join(s.keys)}")
def test_the_site_documents_state_the_configured_rule_values(stated: Stated, lang: str) -> None:
    values = {getattr(stated.owner, key) for key in stated.keys}
    assert len(values) == 1, (
        f"{stated.doc}-{lang}.md states {', '.join(stated.keys)} as one value, but they hold {sorted(values)}"
    )
    [value] = values
    sentence = getattr(stated, lang).format(stated.written(value, lang))
    assert sentence in _document(stated.doc, lang), (
        f"{stated.doc}-{lang}.md doesn't say {sentence!r} ({', '.join(stated.keys)} = {value})"
    )
