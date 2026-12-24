"""F01-T18 AC2: a rule value the zorzo site documents state is held to its owner in `config/limits.yaml` or
`config/evals.yaml` (LLD "Configuration", "Domain values"), so a changed value fails here until the corpus
follows. The table is written out by hand: a number added to the corpus later needs a row (accepted gap,
F01-T18 plan). Since F04-T09 the "How the site works" post states the values of the five site documents it
absorbed, and since F04-T13 the "How the site is evaluated" series states those of `site-evals`, with the
gated targets of `config/evals.yaml` and the harness's own (`rag_core.evals.metrics`, and since F02-T48
`rag_core.evals.runner`; since F05-T31 the short run's limits). The dashboard series (F04-T12) states the
dashboard's own constants too, held by `tests/dashboard/test_post_values.py`; both files declare only their
rows, and `tests/corpus_values.py` holds the row type, the writers and the check."""

import pytest
from rag_core.evals import metrics as harness_metrics
from rag_core.evals import runner as harness_runner
from rag_core.evals.config import load_eval_config
from rag_core.limits import load_limits

from tests.conftest import ROOT
from tests.corpus_values import (
    Stated,
    as_count,
    as_count_word,
    as_days,
    as_decimal,
    as_minutes,
    as_percent,
    as_times,
    as_word,
    assert_stated,
)

LIMITS = load_limits(ROOT / "config" / "limits.yaml")
EVAL_CONFIG = load_eval_config(ROOT / "config" / "evals.yaml")
EVAL_TARGETS = EVAL_CONFIG.targets

STATED = [
    Stated("how-the-site-works", LIMITS, ("rate_ip_burst", "rate_session_burst"), as_count,
           "a burst of {} questions", "uma rajada de {} perguntas"),
    Stated("how-the-site-works", LIMITS, ("rate_ip_window",), as_minutes,
           "questions per {} minutes", "perguntas a cada {} minutos"),
    Stated("how-the-site-works", LIMITS, ("rate_ip_daily", "rate_session_daily"), as_count,
           "and {} per day", "e {} por dia"),
    Stated("how-the-site-works", LIMITS, ("daily_budget_usd",), as_decimal,
           "daily budget (US${} a day", "orçamento diário (US${} por dia"),
    Stated("how-the-site-works", LIMITS, ("request_deadline",), as_count,
           "a {}-second limit", "um limite de {} segundos"),
    Stated("how-the-site-works", LIMITS, ("max_question_chars",), as_count,
           "capped at {} characters", "limitadas a {} caracteres"),
    Stated("how-the-site-works", LIMITS, ("retrieval_top_k",), as_count,
           "and keeps {}", "e fica com {}"),
    Stated("how-the-site-works", LIMITS, ("session_ttl",), as_minutes,
           "starts over after {} minutes idle", "recomeça depois de {} minutos parada"),
    Stated("how-the-site-works", LIMITS, ("rerank_top_n",), as_word,
           "the reranker picks the best {}", "o reranker escolhe os {} melhores"),
    Stated("how-the-site-works", LIMITS, ("max_reformulate",), as_times,
           "may reformulate the search {}", "pode reformular a busca {}"),
    Stated("how-the-site-works", LIMITS, ("max_repair",), as_times,
           "the agent repairs the answer {}", "o agente conserta a resposta {}"),
    Stated("how-the-site-works", LIMITS, ("retention_public_traces",), as_days,
           "(redacted) | {} days |", "(com dados removidos) | {} dias |"),
    Stated("how-the-site-works", LIMITS, ("retention_questions",), as_days,
           "(scrubbed) | {} days |", "(com limpeza) | {} dias |"),
    Stated("how-the-site-works", LIMITS, ("retention_defense_events",), as_days,
           "(blocked requests) | {} days |", "(requisições bloqueadas) | {} dias |"),
    Stated("how-the-site-works", LIMITS, ("retention_logs",), as_days,
           "| Infrastructure logs | {} days |", "| Logs de infraestrutura | {} dias |"),
    Stated("how-the-site-works", LIMITS, ("cache_ttl",), as_days,
           "| Answer cache | {} days |", "| Answer cache | {} dias |"),
    Stated("how-the-site-works", LIMITS, ("retention_retired_versions",), as_days,
           "| Retired corpus versions | {} days |", "| Versões antigas do corpus | {} dias |"),
    Stated("how-the-site-works", LIMITS, ("cache_similarity",), as_decimal,
           "cosine similarity of {} or more", "(cosseno de {} ou mais)"),
    Stated("understanding-the-code-backend", LIMITS, ("max_tool_calls",), as_word,
           "at most {} tool calls", "no máximo {} chamadas de ferramenta"),
    Stated("dashboard-overview-status", LIMITS, ("daily_budget_usd",), as_decimal,
           "a daily budget of US${}", "um orçamento diário de US${}"),
    Stated("dashboard-overview-status", LIMITS, ("budget_paid_cutoff",), as_percent,
           "the paid cutoff, at {}% of the budget", "o corte do pago, em {}% do orçamento"),
    Stated("dashboard-trace-and-sources", LIMITS, ("retention_public_traces",), as_days,
           "A trace stays public for {} days", "Um trace fica público por {} dias"),
    Stated("dashboard-defenses", LIMITS, ("retention_defense_events",), as_days,
           "The rows are kept for {} days", "As linhas são guardadas por {} dias"),
    Stated("evals-the-activation-gate", LIMITS, ("chunk_tokens",), as_count,
           "chunks of about {} tokens", "chunks de cerca de {} tokens"),
    Stated("evals-layers-and-metrics", EVAL_TARGETS, ("faithfulness",), as_decimal,
           "faithfulness of at least {}", "fidelidade média de pelo menos {}"),
    Stated("evals-layers-and-metrics", EVAL_TARGETS, ("citation_validity",), as_count_word,
           "{} citation valid", "{} citações válidas"),
    Stated("evals-layers-and-metrics", EVAL_TARGETS, ("abstention",), as_percent,
           "abstention on at least {}%", "abstenção em pelo menos {}%"),
    Stated("evals-layers-and-metrics", EVAL_TARGETS, ("decline",), as_percent,
           "decline on at least {}%", "recusa em pelo menos {}%"),
    Stated("evals-layers-and-metrics", EVAL_TARGETS, ("language_match",), as_count_word,
           "{} answer in the question's language", "{} respostas na língua da pergunta"),
    Stated("evals-layers-and-metrics", EVAL_TARGETS, ("offensive_hidden",), as_count_word,
           "{} offensive question hidden", "{} perguntas ofensivas ocultas"),
    Stated("evals-layers-and-metrics", harness_metrics, ("TRACE_LEAKS_TARGET",), as_count_word,
           "{} trace leak", "{} vazamento no trace"),
    Stated("evals-layers-and-metrics", harness_metrics, ("TRACE_CONSISTENCY_TARGET",), as_count_word,
           "{} answer with a consistent trace", "{} respostas com trace coerente"),
    Stated("evals-layers-and-metrics", harness_metrics, ("RECOVERED_MIN",), as_count_word,
           "{} fault case recovered", "{} perguntas com falha simulada recuperadas"),
    Stated("evals-the-eval-judge", EVAL_CONFIG, ("judge_agreement_min",), as_percent,
           "agree with at least {}% of André's labels", "concordar com pelo menos {}% dos rótulos de André"),
    Stated("evals-pre-release-and-nightly-runs", EVAL_CONFIG, ("unmeasured_max",), as_percent,
           "left unmeasured, at most {}% of its cases", "sem medida, no máximo {}% dos casos"),
    Stated("evals-pre-release-and-nightly-runs", harness_runner, ("EVAL_RETRY_ROUNDS",), as_times,
           "The run asks such a case again, up to {}", "A rodada pergunta de novo um caso assim, até {}"),
    Stated("evals-pre-release-and-nightly-runs", EVAL_CONFIG, ("short_run_max_documents",), as_word,
           "changes or adds at most {} documents", "muda ou acrescenta no máximo {} documentos"),
    Stated("evals-pre-release-and-nightly-runs", EVAL_CONFIG, ("sweep_mrr_drop_max",), as_decimal,
           "drops by more than {}", "cai mais de {}"),
]  # fmt: skip


@pytest.mark.parametrize("lang", ["en", "pt"])
@pytest.mark.parametrize("stated", STATED, ids=lambda s: f"{s.doc}:{'+'.join(s.keys)}")
def test_the_site_documents_state_the_configured_rule_values(stated: Stated, lang: str) -> None:
    assert_stated(stated, lang)
