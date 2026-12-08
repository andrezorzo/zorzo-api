"""Rule values from `config/limits.yaml` (LLD "Values and configuration"); an invalid file stops the app."""

from pathlib import Path
from typing import Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

# Floors that catch a units slip (90 meant as days) before the retention job deletes nearly every row; the
# dashboard's reader keeps the same ones (LLD "6.11 Retention", runner).
RETENTION_FLOOR_S = 86400  # one day
SESSION_TTL_FLOOR_S = 60


class Limits(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    max_question_chars: int = Field(gt=0)
    max_body_bytes: int = Field(gt=0)
    ping_interval: float = Field(gt=0)
    request_deadline: float = Field(gt=0)
    retrieval_top_k: int = Field(gt=0)
    rrf_k: int = Field(gt=0)
    rerank_top_n: int = Field(gt=0)
    degraded_max_passages: int = Field(gt=0)
    chunk_tokens: int = Field(gt=0)
    chunk_overlap: float = Field(ge=0, lt=1)
    search_min_similarity: float = Field(ge=-1, le=1)
    # Rate limit (LLD "6.7 Rate limit"); the burst window is shared by the IP and session buckets.
    rate_ip_burst: int = Field(ge=1)
    rate_ip_window: float = Field(gt=0)
    rate_ip_daily: int = Field(ge=1)
    rate_session_burst: int = Field(ge=1)
    rate_session_daily: int = Field(ge=1)
    timeout_turnstile: float = Field(gt=0)
    # Model gateway (LLD "6.2 Daily budget", "6.6 Circuit breaker", "6.8 Free quota", "6.10 Alerts").
    timeout_route: float = Field(gt=0)
    timeout_rerank: float = Field(gt=0)
    timeout_answer: float = Field(gt=0)
    timeout_judge: float = Field(gt=0)
    daily_budget_usd: float = Field(ge=0)
    budget_paid_cutoff: float = Field(gt=0, le=1)
    request_cost_cap_usd: float = Field(ge=0)
    breaker_cooldown: float = Field(gt=0)
    alert_repeat_after: float = Field(gt=0)
    # Retention (LLD "6.11"): a public trace's `expires_at` is its write time plus this.
    retention_public_traces: float = Field(ge=RETENTION_FLOOR_S)
    # Read only by the dashboard's retention command; validated here with the rest of the file.
    retention_questions: float = Field(ge=RETENTION_FLOOR_S)
    retention_logs: float = Field(ge=RETENTION_FLOOR_S)
    retention_retired_versions: float = Field(ge=RETENTION_FLOOR_S)
    retention_defense_events: float = Field(ge=RETENTION_FLOOR_S)
    # Agent run (LLD "6.3 Agent run").
    answer_reserve: float = Field(gt=0)
    # What the calls after the draft (repair, contract fallback, language retry) leave the judge.
    verify_reserve: float = Field(gt=0)
    max_reformulate: int = Field(ge=0)
    max_repair: int = Field(ge=0)
    recursion_limit: int = Field(gt=0)
    # Tool step (LLD "6.3 Agent run", "Tool step"): its tool calls and model calls per run, and a tool's time.
    max_tool_calls: int = Field(ge=1)
    max_loop_model_calls: int = Field(ge=1)
    timeout_get_document: float = Field(gt=0)
    timeout_search_corpus: float = Field(gt=0)  # seconds per search_corpus attempt
    timeout_list_projects: float = Field(gt=0)  # seconds per list_projects attempt
    context_max_tokens: int = Field(gt=0)
    answer_words_default: int = Field(gt=0)  # what an answer aims at
    answer_words_max: int = Field(gt=0)  # how far it goes when the visitor asks for more detail
    # Conversation (LLD "6.3 Agent run"): what `route` reads of earlier turns, and when it starts over.
    history_turns: int = Field(gt=0)
    history_summary_tokens: int = Field(ge=0)
    history_max_tokens: int = Field(ge=0)
    session_ttl: float = Field(ge=SESSION_TTL_FLOOR_S)
    # Answer cache (LLD "6.9 Answer cache"): reused at this cosine similarity or above, for this long.
    cache_similarity: float = Field(gt=0, le=1)
    cache_ttl: float = Field(gt=0)
    # Degraded mode (LLD "6.9 Answer cache"): a detected language below this confidence counts as unknown.
    language_detect_min: float = Field(ge=0, le=1)
    # Guard (LLD "Security"): the injection classifier blocks at this score or above; calibrated at M3.
    guard_threshold: float = Field(gt=0, le=1)
    # Off until they are calibrated on the eval set at M3: abstain only on no passage, always assess.
    relevance_floor: float | None = None
    assess_skip_score: float | None = None

    @model_validator(mode="after")
    def _reserves_fit_their_steps(self) -> Self:
        """The reserves of LLD "6.3 Agent run", "Deadlines propagate": `answer` starts with time left in the
        request and more than the judge's timeout, and what the calls after the draft leave the judge fits in
        that timeout."""
        if self.answer_reserve >= self.request_deadline:
            raise ValueError("answer_reserve must be shorter than request_deadline")
        if self.answer_reserve <= self.timeout_judge:
            raise ValueError(
                f"answer_reserve ({self.answer_reserve}) must be longer than "
                f"timeout_judge ({self.timeout_judge})"
            )
        if self.verify_reserve > self.timeout_judge:
            raise ValueError(
                f"verify_reserve ({self.verify_reserve}) must be at most timeout_judge ({self.timeout_judge})"
            )
        return self


def load_limits(path: Path) -> Limits:
    return Limits.model_validate(yaml.safe_load(path.read_text()))
