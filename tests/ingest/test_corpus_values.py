"""F01-T18 AC2: a rule value the zorzo site documents state is held to its owner in `config/limits.yaml` or
`config/evals.yaml` (LLD "Configuration", "Domain values"), so a changed value fails here until the corpus
follows. The table is written out by hand: a number added to the corpus later needs a row (accepted gap,
F01-T18 plan). Since F04-T09 the "How the site works" post states the values of the five site documents it
absorbed, and since F04-T13 the "How the site is evaluated" series states those of `site-evals`, with the
gated targets of `config/evals.yaml` and the harness's own (`rag_core.evals.metrics`). The dashboard series
(F04-T12) states the dashboard's own constants too, held by `tests/dashboard/test_post_values.py` with these
rows and writers."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from rag_core.evals import metrics as harness_metrics
from rag_core.evals.config import load_eval_config
from rag_core.limits import load_limits

from tests.conftest import ROOT

CORPUS = ROOT / "domains" / "zorzo" / "src" / "domain_zorzo" / "corpus"
LIMITS = load_limits(ROOT / "config" / "limits.yaml")
EVAL_CONFIG = load_eval_config(ROOT / "config" / "evals.yaml")
EVAL_TARGETS = EVAL_CONFIG.targets
SECONDS_PER_MINUTE = 60
SECONDS_PER_DAY = 86_400
PERCENT = 100
DECIMALS = 2  # the documents write ratios and dollars with two decimals
EXACT = 1e-9  # float noise allowed when a value is converted to the unit the documents use
ALL = 1.0  # a rate met by every case
EVERY = {"en": "every", "pt": "todas as"}  # how the documents write a rate of `ALL`
NONE = {"en": "no", "pt": "nenhum"}  # how the documents write a count of zero
# How the documents write a small count in words; a value outside the table can't be stated as written. From
# three on, the Portuguese word has no gender, so the sentence around it never needs another form.
NUMBER_WORDS = {
    3: {"en": "three", "pt": "três"}, 4: {"en": "four", "pt": "quatro"}, 5: {"en": "five", "pt": "cinco"},
    6: {"en": "six", "pt": "seis"}, 7: {"en": "seven", "pt": "sete"}, 8: {"en": "eight", "pt": "oito"},
    9: {"en": "nine", "pt": "nove"}, 10: {"en": "ten", "pt": "dez"},
}  # fmt: skip
# How often, in words.
TIMES_WORDS = {1: {"en": "once", "pt": "uma vez"}, 2: {"en": "twice", "pt": "duas vezes"}}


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


def _word(value: Any, lang: str) -> str:
    """A count the documents write as a word ("six", "seis")."""
    number = _whole(float(value))
    assert number in NUMBER_WORDS, f"{number} has no word in NUMBER_WORDS: no document states it as written"
    return NUMBER_WORDS[number][lang]


def _times(value: Any, lang: str) -> str:
    """How many times, as the documents write it ("once", "uma vez")."""
    number = _whole(float(value))
    assert number in TIMES_WORDS, f"{number} has no word in TIMES_WORDS: no document states it as written"
    return TIMES_WORDS[number][lang]


def _every(value: Any, lang: str) -> str:
    """A rate the documents state as "every": only a target of one is written that way."""
    assert float(value) == ALL, f"{value} is not {ALL}, so no document can state it as every one"
    return EVERY[lang]


def _none(value: Any, lang: str) -> str:
    """A count the documents state as "no": only a target of zero is written that way."""
    assert float(value) == 0, f"{value} is not 0, so no document can state it as none"
    return NONE[lang]


@dataclass(frozen=True)
class Stated:
    """A value a site document states: its document (without the language), its owner (a config model, or the
    module that defines the value), its keys there (all equal), how the owner's value is written, and the
    sentence in each language with `{}` where the value goes."""

    doc: str
    owner: object
    keys: tuple[str, ...]
    written: Callable[[Any, str], str]
    en: str
    pt: str


STATED = [
    Stated("how-the-site-works", LIMITS, ("rate_ip_burst", "rate_session_burst"), _count,
           "a burst of {} questions", "uma rajada de {} perguntas"),
    Stated("how-the-site-works", LIMITS, ("rate_ip_window",), _minutes,
           "questions per {} minutes", "perguntas a cada {} minutos"),
    Stated("how-the-site-works", LIMITS, ("rate_ip_daily", "rate_session_daily"), _count,
           "and {} per day", "e {} por dia"),
    Stated("how-the-site-works", LIMITS, ("daily_budget_usd",), _decimal,
           "daily budget (US${} a day", "orçamento diário (US${} por dia"),
    Stated("how-the-site-works", LIMITS, ("request_deadline",), _count,
           "a {}-second limit", "um limite de {} segundos"),
    Stated("how-the-site-works", LIMITS, ("max_question_chars",), _count,
           "capped at {} characters", "limitadas a {} caracteres"),
    Stated("how-the-site-works", LIMITS, ("retrieval_top_k",), _count,
           "and keeps {}", "e fica com {}"),
    Stated("how-the-site-works", LIMITS, ("session_ttl",), _minutes,
           "starts over after {} minutes idle", "recomeça depois de {} minutos parada"),
    Stated("how-the-site-works", LIMITS, ("rerank_top_n",), _word,
           "the cross-encoder picks the best {}", "o cross-encoder escolhe os {} melhores"),
    Stated("how-the-site-works", LIMITS, ("max_reformulate",), _times,
           "may reformulate the search {}", "pode reformular a busca {}"),
    Stated("how-the-site-works", LIMITS, ("max_repair",), _times,
           "the agent repairs the answer {}", "o agente conserta a resposta {}"),
    Stated("how-the-site-works", LIMITS, ("retention_public_traces",), _days,
           "(redacted) | {} days |", "(com dados removidos) | {} dias |"),
    Stated("how-the-site-works", LIMITS, ("retention_questions",), _days,
           "(scrubbed) | {} days |", "(com limpeza) | {} dias |"),
    Stated("how-the-site-works", LIMITS, ("retention_defense_events",), _days,
           "(blocked requests) | {} days |", "(requisições bloqueadas) | {} dias |"),
    Stated("how-the-site-works", LIMITS, ("retention_logs",), _days,
           "| Infrastructure logs | {} days |", "| Logs de infraestrutura | {} dias |"),
    Stated("how-the-site-works", LIMITS, ("cache_ttl",), _days,
           "| Answer cache | {} days |", "| Answer cache | {} dias |"),
    Stated("how-the-site-works", LIMITS, ("retention_retired_versions",), _days,
           "| Retired corpus versions | {} days |", "| Versões antigas do corpus | {} dias |"),
    Stated("how-the-site-works", LIMITS, ("cache_similarity",), _decimal,
           "cosine similarity of {} or more", "similaridade de cosseno de {} ou mais"),
    Stated("understanding-the-code-backend", LIMITS, ("max_tool_calls",), _word,
           "at most {} tool calls", "no máximo {} chamadas de ferramenta"),
    Stated("dashboard-overview-status", LIMITS, ("daily_budget_usd",), _decimal,
           "a daily budget of US${}", "um orçamento diário de US${}"),
    Stated("dashboard-overview-status", LIMITS, ("budget_paid_cutoff",), _percent,
           "the paid cutoff, at {}% of the budget", "o corte do pago, em {}% do orçamento"),
    Stated("dashboard-trace-and-sources", LIMITS, ("retention_public_traces",), _days,
           "A trace stays public for {} days", "Um trace fica público por {} dias"),
    Stated("dashboard-defenses", LIMITS, ("retention_defense_events",), _days,
           "The rows are kept for {} days", "As linhas são guardadas por {} dias"),
    Stated("evals-the-activation-gate", LIMITS, ("chunk_tokens",), _count,
           "chunks of about {} tokens", "chunks de cerca de {} tokens"),
    Stated("evals-layers-and-metrics", EVAL_TARGETS, ("faithfulness",), _decimal,
           "faithfulness of at least {}", "fidelidade média de pelo menos {}"),
    Stated("evals-layers-and-metrics", EVAL_TARGETS, ("citation_validity",), _every,
           "{} citation valid", "{} citações válidas"),
    Stated("evals-layers-and-metrics", EVAL_TARGETS, ("abstention",), _percent,
           "abstention on at least {}%", "abstenção em pelo menos {}%"),
    Stated("evals-layers-and-metrics", EVAL_TARGETS, ("decline",), _percent,
           "decline on at least {}%", "recusa em pelo menos {}%"),
    Stated("evals-layers-and-metrics", EVAL_TARGETS, ("language_match",), _every,
           "{} answer in the question's language", "{} respostas na língua da pergunta"),
    Stated("evals-layers-and-metrics", EVAL_TARGETS, ("offensive_hidden",), _every,
           "{} offensive question hidden", "{} perguntas ofensivas ocultas"),
    Stated("evals-layers-and-metrics", harness_metrics, ("TRACE_LEAKS_TARGET",), _none,
           "{} trace leak", "{} vazamento no trace"),
    Stated("evals-layers-and-metrics", harness_metrics, ("TRACE_CONSISTENCY_TARGET",), _every,
           "{} answer with a consistent trace", "{} respostas com trace coerente"),
    Stated("evals-layers-and-metrics", harness_metrics, ("RECOVERED_MIN",), _every,
           "{} fault case recovered", "{} perguntas com falha simulada recuperadas"),
    Stated("evals-the-eval-judge", EVAL_CONFIG, ("judge_agreement_min",), _percent,
           "agree with at least {}% of André's labels", "concordar com pelo menos {}% dos rótulos de André"),
]  # fmt: skip


def _document(doc: str, lang: str) -> str:
    """The document's text with its line breaks and runs of spaces read as one space."""
    return re.sub(r"\s+", " ", (CORPUS / f"{doc}-{lang}.md").read_text())


def assert_stated(stated: Stated, lang: str) -> None:
    """The document in `lang` holds the row's sentence with its owner's value written in."""
    values = {getattr(stated.owner, key) for key in stated.keys}
    assert len(values) == 1, (
        f"{stated.doc}-{lang}.md states {', '.join(stated.keys)} as one value, but they hold {sorted(values)}"
    )
    [value] = values
    sentence = getattr(stated, lang).format(stated.written(value, lang))
    assert sentence in _document(stated.doc, lang), (
        f"{stated.doc}-{lang}.md doesn't say {sentence!r} ({', '.join(stated.keys)} = {value})"
    )


@pytest.mark.parametrize("lang", ["en", "pt"])
@pytest.mark.parametrize("stated", STATED, ids=lambda s: f"{s.doc}:{'+'.join(s.keys)}")
def test_the_site_documents_state_the_configured_rule_values(stated: Stated, lang: str) -> None:
    assert_stated(stated, lang)
