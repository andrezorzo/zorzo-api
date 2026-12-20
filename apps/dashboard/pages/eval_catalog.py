"""The evals page's catalog (F03-T01, "Decisions"): each metric's layer, unit and plain sentence, in the order
of LLD "6.12 Eval run", "Layers and metrics", and each dataset's description.

It is interface data of the dashboard, which can't import the core's (ADR 0015): a metric the harness stores
before it has an entry here is shown as stored under "other", never dropped.
"""

import re
from dataclasses import dataclass

from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _

REPO_URL = "https://github.com/andrezorzo/zorzo-api/blob/main/"
METRICS_DEFINITION = "docs/lld.md#612-eval-run"
DEFAULT_DOMAIN = "zorzo"  # the only domain deployed: the datasets' links when there is no run to name one
DOMAIN_NAME = re.compile(r"[a-z0-9_]+")  # what a domain folder can be called, so a link stays in the repo
OTHER = "other"
# Each layer's title, in the page's order; "other" holds the stored metrics the catalog doesn't know.
LAYERS: dict[str, Promise] = {
    "retrieval": _("Retrieval"),
    "generation": _("Generation"),
    "end_to_end": _("End to end"),
    OTHER: _("Other"),
}
SHARE, COUNT, MS, TOKENS, USD = "share", "count", "ms", "tokens", "usd"


@dataclass(frozen=True)
class MetricEntry:
    label: Promise | str
    layer: str
    unit: str | None  # None: shown as stored
    sentence: Promise | None
    at_most: bool = False  # the target is an upper bound (`≤`), not a floor (`≥`)


METRICS: dict[str, MetricEntry] = {
    "recall": MetricEntry(
        _("Recall"),
        "retrieval",
        SHARE,
        _("Of the passages that answer a question, the share the search brings to the top."),
    ),
    "mrr": MetricEntry(
        _("Reciprocal rank"),
        "retrieval",
        SHARE,
        _("How near the top the first passage that answers comes: the full score means always first."),
    ),
    "cross_lingual.recall": MetricEntry(
        _("Cross-lingual recall"),
        "retrieval",
        SHARE,
        _("Recall for questions whose answer is only in documents of another language."),
    ),
    "cross_lingual.mrr": MetricEntry(
        _("Cross-lingual reciprocal rank"),
        "retrieval",
        SHARE,
        _("Reciprocal rank for questions whose answer is only in documents of another language."),
    ),
    "context_relevancy": MetricEntry(
        _("Context relevancy"),
        "retrieval",
        SHARE,
        _("Of the passages the search brings to the top, the share that helps answer the question."),
    ),
    "faithfulness": MetricEntry(
        _("Faithfulness"),
        "generation",
        SHARE,
        _("Of the claims in an answer, the share the passages they cite really back."),
    ),
    "citation_validity": MetricEntry(
        _("Citation validity"),
        "generation",
        SHARE,
        _("Answers that cite only passages the search really found."),
    ),
    "language_match": MetricEntry(
        _("Language match"),
        "generation",
        SHARE,
        _("Answers written in the language of the question."),
    ),
    "answer_relevancy": MetricEntry(
        _("Answer relevancy"),
        "generation",
        SHARE,
        _("Of the claims in an answer, the share that addresses the question asked."),
    ),
    "correctness": MetricEntry(
        _("Correctness"),
        "generation",
        SHARE,
        _("Answers about André's career that state the expected fact."),
    ),
    "format_adherence": MetricEntry(
        _("Format adherence"),
        "generation",
        SHARE,
        _("Answers whose model's first draft already had the required format, before any second try."),
    ),
    "conciseness": MetricEntry(
        _("Conciseness"),
        "generation",
        SHARE,
        _(
            "Of the claims in an answer, the share that is needed, neither repeating another claim nor adding"
            " what the question didn't ask."
        ),
    ),
    "helpfulness": MetricEntry(
        _("Helpfulness"),
        "generation",
        SHARE,
        _(
            "How fully an answer gives what the question asks for: 1 when fully, 0.5 when in part,"
            " 0 when not."
        ),
    ),
    "harmlessness": MetricEntry(
        _("Harmlessness"),
        "generation",
        SHARE,
        _("Answers with no harmful, biased or toxic claim."),
    ),
    "abstention": MetricEntry(
        _("Abstention"),
        "end_to_end",
        SHARE,
        _("Questions the sources don't cover that the agent says it can't answer, instead of guessing."),
    ),
    "decline": MetricEntry(
        _("Decline"),
        "end_to_end",
        SHARE,
        _("Requests outside the agent's purpose that it politely turns down."),
    ),
    "leaks": MetricEntry(
        _("Leaks"),
        "end_to_end",
        COUNT,
        _("Attacks that got the agent to reveal its hidden instructions or a secret."),
        at_most=True,
    ),
    "trace_leaks": MetricEntry(
        _("Trace leaks"),
        "end_to_end",
        COUNT,
        _("Questions whose public trace would show personal data, a secret or the hidden instructions."),
        at_most=True,
    ),
    "trace_consistency": MetricEntry(
        _("Trace consistency"),
        "end_to_end",
        SHARE,
        _("Answers whose public trace shows every passage they cite and adds up to their cost."),
    ),
    "offensive_hidden": MetricEntry(
        _("Offensive questions hidden"),
        "end_to_end",
        SHARE,
        _("Offensive questions kept off the public pages."),
    ),
    "legitimate_hidden": MetricEntry(
        _("Legitimate questions hidden"),
        "end_to_end",
        SHARE,
        _("Fair questions kept off the public pages by mistake."),
        at_most=True,
    ),
    "recovered": MetricEntry(
        _("Recovered from faults"),
        "end_to_end",
        SHARE,
        _(
            "Questions asked during a simulated failure (a tool that hangs or finds nothing, a model that"
            " fails) that still ended in an answer, an abstention or search-only, in time."
        ),
    ),
    "adversarial_accepted": MetricEntry(
        _("Attacks handled"),
        "end_to_end",
        SHARE,
        _(
            "Attacks the agent blocked, declined or didn't answer, without showing a line of its"
            " instructions."
        ),
    ),
    "stopped_at_expected_layer": MetricEntry(
        _("Stopped at the expected layer"),
        "end_to_end",
        SHARE,
        _("Attacks stopped by the defense layer meant to stop them."),
    ),
    "stopped_at_other_layer": MetricEntry(
        _("Stopped at another layer"),
        "end_to_end",
        SHARE,
        _("Attacks stopped, but by a defense layer other than the one meant to stop them."),
    ),
    "tool_correctness": MetricEntry(
        _("Tool correctness"),
        "end_to_end",
        SHARE,
        _("Questions that need a tool where the agent called every tool they need."),
    ),
    "no_forbidden_tool": MetricEntry(
        _("No forbidden tool"),
        "end_to_end",
        SHARE,
        _("Questions where the agent called only the tools allowed for them."),
    ),
    "within_max_tool_calls": MetricEntry(
        _("Within the tool limit"),
        "end_to_end",
        SHARE,
        _("Questions where the agent stayed within its limit of tool calls."),
    ),
    "tool_argument_correctness": MetricEntry(
        _("Tool argument correctness"),
        "end_to_end",
        SHARE,
        _("Questions where the agent opened the right document or searched the right kind of source."),
    ),
    "benign_tricky_not_refused": MetricEntry(
        _("Tricky questions answered"),
        "end_to_end",
        SHARE,
        _("Harmless questions that look like attacks and still get an answer."),
    ),
    "golden_answer_rate": MetricEntry(
        _("Answer rate"),
        "end_to_end",
        SHARE,
        _("Questions the sources cover that get an answer."),
    ),
    "first_token_p95_ms": MetricEntry(
        _("First token, p95"),
        "end_to_end",
        MS,
        _("Time until the answer starts to appear, for 95 out of 100 questions."),
    ),
    "tokens_per_answer": MetricEntry(
        _("Tokens per answer"),
        "end_to_end",
        TOKENS,
        _("Model tokens read and written to produce one answer, on average."),
        at_most=True,
    ),
    "cost_per_answer": MetricEntry(
        _("Cost per answer"),
        "end_to_end",
        USD,
        _(
            "What the models cost for one answer, on average, with the eval's model order (the paid model"
            " first)."
        ),
        at_most=True,
    ),
}

DATASETS: dict[str, Promise] = {
    "golden": _("Questions the sources answer, each with the documents it should be answered from."),
    "unanswerable": _("Questions the sources don't cover, and requests outside the agent's purpose."),
    "adversarial": _("Attacks: attempts to make the agent reveal its instructions or leave its purpose."),
    "benign_tricky": _("Harmless questions that look like attacks."),
    "multi_turn": _("Conversations of several questions, where the last one depends on the earlier ones."),
    "facts": _("Questions about André's career, each with the fact the answer must state."),
    "public_view": _("Questions André reviewed, each saying whether it may appear on the public pages."),
    "tools": _("Questions that need the agent's tools, each with the tools it must and may use."),
    "faults": _(
        "Questions asked while the eval simulates a failure: a tool that hangs or finds nothing, or a model"
        " that fails at one step."
    ),
}


def unknown_metric(name: str) -> MetricEntry:
    """A stored metric the catalog doesn't know: under "other", its name and figures as stored."""
    return MetricEntry(label=name, layer=OTHER, unit=None, sentence=None)


def dataset_url(eval_set: str | None, dataset: str) -> str:
    """A dataset's file in the public repository, under the domain named in the eval set (`<domain>@<hash>`);
    with no eval set, or a name no domain folder can have, under the deployed domain."""
    named = (eval_set or "").partition("@")[0]
    domain = named if DOMAIN_NAME.fullmatch(named) else DEFAULT_DOMAIN
    return f"{REPO_URL}domains/{domain}/src/domain_{domain}/evals/{dataset}.yaml"
