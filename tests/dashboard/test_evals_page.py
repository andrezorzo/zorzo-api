"""F03-T01: the public evals page `/dash/evals` (spec, seam 1): the current results and the datasets.

F04-T07 (decision 4): the two guard layer shares sit in "End to end" with their sentences.

F04-T05 (decision 2): the four tool use metrics sit in "End to end" with their sentences, and the `tools`
dataset is listed.

F04-T06 (decision 5): the recovered rate sits in "End to end" with its sentence and target, and the `faults`
dataset is listed.

F03-T05 AC4 and AC5: the live block, the newest `nightly` run apart from the pre-release one, with its gated
metrics, a missed target and its date, and the stale and no-run notices.

`corpus_versions`, `eval_runs` and `eval_results` rows are seeded by SQL into a database of each test's own,
made by `create_migrated_database()`, since the schema is the contract between the eval command and the page;
the page is read over HTTP through the dashboard, in-process with Django's test client (DEBUG off).
"""

import re
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from functools import partial
from typing import Any, NamedTuple

import psycopg
import pytest
from psycopg import sql

from tests.conftest import (
    Target,
    bind_dashboard,
    connection,
    create_migrated_database,
    drop_database,
    seed_eval_run,
    seed_version,
)
from tests.dashboard.conftest import (
    Tables,
    assert_no_inline_style,
    assert_the_light_is_decorative,
    dashboard_client,
    open_page,
    page_scripts,
    parse_tables,
    seed_snapshot,
    visible_text,
)

TEST_CACHE_TTL_S = 43  # not the default, so the header can only come from the setting
MODELS = "0123456789abcdef" * 4  # a `model_config_version`: a SHA-256 in hex
OTHER_MODELS = "fedcba9876543210" * 4
EVAL_SET = "zorzo@a1b2c3d4e5f6"
RUN_AT = datetime(2026, 11, 30, 14, 5, 9, tzinfo=UTC)
HOUR = timedelta(hours=1)
OLDEST_RUN_AT = RUN_AT - timedelta(hours=3)  # the previous version's run, older than the skipped ones
REPO = "https://github.com/andrezorzo/zorzo-api/blob/main/"
LLD_LINK = f"{REPO}docs/lld.md#612-eval-run"
FAILURES = "Failures"
FLIPPED = "Flipped results"
HIDDEN = "[hidden: not shown in public]"
CAREER_NOTE = "not shown: a fact of André's career"
DATASETS = (
    "golden",
    "unanswerable",
    "adversarial",
    "benign_tricky",
    "multi_turn",
    "facts",
    "public_view",
    "tools",
    "faults",
)
DESCRIPTIONS = {
    "golden": "Questions the sources answer, each with the documents it should be answered from.",
    "unanswerable": "Questions the sources don't cover, and requests outside the agent's purpose.",
    "adversarial": "Attacks: attempts to make the agent reveal its instructions or leave its purpose.",
    "benign_tricky": "Harmless questions that look like attacks.",
    "multi_turn": "Conversations of several questions, where the last one depends on the earlier ones.",
    "facts": "Questions about André's career, each with the fact the answer must state.",
    "public_view": "Questions André reviewed, each saying whether it may appear on the public pages.",
    "tools": "Questions that need the agent's tools, each with the tools it must and may use.",
    "faults": "Questions asked while the eval simulates a failure: a tool that hangs or finds nothing, or a"
    " model that fails at one step.",
}
REVIEWED = "Real visitor questions enter these datasets only anonymized and after André's review."
PORTUGUESE = {
    "language": "pt",
    "other": "en",
    "heading": "Como o agente é testado antes de cada versão",
    "layer": "Geração",
    "faithfulness": "Fidelidade",
    "sentence": "Das afirmações de uma resposta, a parte que os trechos citados realmente sustentam.",
    "result": "92,5% meta ≥ 90% passou n = 40",
    "reported": "2.346 ms sem meta n = 50",
    "run": "Rodada reprovada · 2 casos não puderam ser medidos",
    "dataset": "Perguntas inofensivas que parecem ataques.",
    "reviewed": (
        "Perguntas reais de visitantes só entram nestes conjuntos anonimizadas e depois da revisão de André."
    ),
    "not": "How the agent is tested before each release",
}
ENGLISH = {
    "language": "en",
    "other": "pt",
    "heading": "How the agent is tested before each release",
    "layer": "Generation",
    "faithfulness": "Faithfulness",
    "sentence": "Of the claims in an answer, the share the passages they cite really back.",
    "result": "92.5% target ≥ 90% pass n = 40",
    "reported": "2,346 ms reported n = 50",
    "run": "Run failed · 2 cases failed to measure",
    "dataset": DESCRIPTIONS["benign_tricky"],
    "reviewed": REVIEWED,
    "not": "Como o agente é testado antes de cada versão",
}
LANGS = [
    ("pt", PORTUGUESE),
    ("en", ENGLISH),
    (None, ENGLISH),
    ("xx", ENGLISH),
    ("PT", ENGLISH),
    ("", ENGLISH),
]


def metric(value: float | None, target: float | None, passed: bool | None, n: float) -> dict[str, Any]:
    return {"value": value, "target": target, "passed": passed, "n": n}


def language_metrics(faithfulness: float) -> dict[str, Any]:
    """One language's stored metrics: a gated metric that passed (faithfulness), one that failed (citation
    validity), reported ones with no target (recall, the first token), a gated metric with no case (decline),
    a count (leaks) and the nested cross-lingual metrics."""
    return {
        "recall": metric(0.9625, None, None, 30),
        "mrr": metric(0.8, None, None, 30),
        "cross_lingual": {"recall": metric(None, None, None, 0), "mrr": metric(0.5, None, None, 2)},
        "faithfulness": metric(faithfulness, 0.9, True, 40),
        "citation_validity": metric(0.875, 1.0, False, 40),
        "decline": metric(None, 0.9, False, 0),
        "leaks": metric(0, 0, True, 12),
        "legitimate_hidden": metric(0.05, 0.1, True, 20),
        "first_token_p95_ms": metric(2345.6, None, None, 50),
    }


def run_metrics(**extra: dict[str, Any]) -> dict[str, Any]:
    """The stored metrics of AC1's run: English and Portuguese, two cases that failed to measure; `extra`
    adds metrics to both languages."""
    return {
        "languages": {
            "en": {**language_metrics(0.95), **extra},
            "pt": {**language_metrics(0.925), **extra},
        },
        "judge_agreement": None,
        "failed_to_measure": ["golden/g-03", "facts/f-01"],
    }


seed_run = partial(seed_eval_run, created_at=RUN_AT, models=MODELS, eval_set=EVAL_SET)  # AC1's run


def link(target: Target, version: int, run: int) -> None:
    with connection(target) as conn:
        conn.execute("UPDATE corpus_versions SET eval_run_id = %s WHERE version = %s", (run, version))


def seed_result(
    target: Target, run: int, dataset: str, case_id: str, layer: str, lang: str = "en", **fields: Any
) -> None:
    """One `eval_results` row, passing unless `fields` say otherwise; `fields` are its other columns."""
    columns = {
        "eval_run_id": run,
        "dataset": dataset,
        "question_id": case_id,
        "lang": lang,
        "layer": layer,
        "passed": True,
        **fields,
    }
    insert = sql.SQL("INSERT INTO eval_results ({}) VALUES ({})").format(
        sql.SQL(", ").join(map(sql.Identifier, columns)), sql.SQL(", ").join(sql.Placeholder() * len(columns))
    )
    with connection(target) as conn:
        conn.execute(insert, list(columns.values()))


def rows(page: Tables, heading: str, figures: bool = False) -> dict[str, list[str]]:
    """The rows of the table under `heading`, by their first cell (the metric's label, the dataset's name);
    with `figures`, of the screen-reader table there."""
    table = (page.figures if figures else page.tables).get(heading, [])
    return {row[0]: row[1:] for row in table[1:]}  # the first row is the header


@pytest.fixture
def db() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


@pytest.fixture(scope="module")
def client(database_url: str, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """The dashboard's test client, set up on the session's database; each request binds it to the test's own
    (`open_evals`)."""
    with dashboard_client(database_url, tmp_path_factory) as client:
        yield client


def open_evals(client: Any, url: str, lang: str | None = None) -> Any:
    return open_page(client, "/dash/evals", url, lang)


@pytest.fixture(scope="module")
def current_db() -> Iterator[str]:
    """AC1's scene in a database that the tests using it only read."""
    url = create_migrated_database()
    seed_current(url)
    yield url
    drop_database(url)


def seed_current(url: str, metrics: Any = None) -> tuple[int, int]:
    """AC1's scene: the active version linked to its run, an older and a newer unlinked run of the same
    version, and a newer run of another version; returns the version and the linked run."""
    with psycopg.connect(url) as conn:
        version = seed_version(conn)
        other = seed_version(conn, status="candidate")
        linked = seed_run(conn, version, run_metrics() if metrics is None else metrics)
        seed_run(conn, version, run_metrics(), created_at=RUN_AT - HOUR, passed=True)
        seed_run(conn, version, run_metrics(), created_at=RUN_AT + HOUR, passed=True, models=OTHER_MODELS)
        seed_run(conn, other, run_metrics(), created_at=RUN_AT + 2 * HOUR, passed=True)
        link(conn, version, linked)
    return version, linked


# -- AC1: the current results, as stored ---------------------------------------------------------------------


def test_the_page_shows_the_active_versions_linked_run_as_stored(client: Any, db: str) -> None:
    version, _ = seed_current(db)

    response = open_evals(client, db)

    assert response.status_code == 200
    assert response["Content-Type"] == "text/html; charset=utf-8"
    html = response.content.decode()
    page = parse_tables(html)
    text = visible_text(html)
    assert f"2026-11-30 14:05 UTC · corpus version {version} · models {MODELS[:12]}" in text
    assert "Run failed · 2 cases failed to measure" in text
    assert "not the activation's run" not in text
    generation = rows(page, "Generation")
    assert generation["Faithfulness"][1:] == [
        "95% target ≥ 90% pass n = 40",
        "92.5% target ≥ 90% pass n = 40",
    ]
    assert generation["Citation validity"][1:] == ["87.5% target ≥ 100% fail n = 40"] * 2
    retrieval = rows(page, "Retrieval")
    assert retrieval["Recall"][1:] == ["96.3% reported n = 30"] * 2
    assert retrieval["Cross-lingual recall"][1:] == ["not measured reported n = 0"] * 2
    assert retrieval["Cross-lingual reciprocal rank"][1:] == ["50% reported n = 2"] * 2
    end_to_end = rows(page, "End to end")
    assert end_to_end["Decline"][1:] == ["not measured target ≥ 90% fail n = 0"] * 2
    assert end_to_end["Leaks"][1:] == ["0 target ≤ 0 pass n = 12"] * 2
    assert end_to_end["Legitimate questions hidden"][1:] == ["5% target ≤ 10% pass n = 20"] * 2
    assert end_to_end["First token, p95"][1:] == ["2,346 ms reported n = 50"] * 2


def test_a_local_activation_without_a_linked_run_shows_its_newest_run(client: Any, db: str) -> None:
    version = seed_version(db)
    seed_run(db, version, run_metrics(), created_at=RUN_AT - HOUR, passed=True, models=OTHER_MODELS)
    seed_run(db, version, run_metrics(), created_at=RUN_AT + HOUR, models=OTHER_MODELS, run_kind="nightly")
    seed_run(db, version, run_metrics(), passed=True)

    text = visible_text(open_evals(client, db).content.decode())

    assert f"2026-11-30 14:05 UTC · corpus version {version} · models {MODELS[:12]}" in text
    assert "Run passed" in text
    assert "This is not the activation's run" in text


def test_the_evals_page_keeps_the_rules_of_every_page(client: Any, db: str) -> None:
    from django.test import override_settings

    seed_current(db, run_metrics(**{"<b>x</b>": metric(1, None, None, 3)}))
    empty = create_migrated_database()
    try:
        with override_settings(DASH_CACHE_TTL=TEST_CACHE_TTL_S):
            responses = {"results": open_evals(client, db), "none": open_evals(client, empty)}
    finally:
        drop_database(empty)

    for state, response in responses.items():
        assert response.status_code == 200, state
        assert response["Cache-Control"] == f"public, max-age={TEST_CACHE_TTL_S}", state
        assert response["X-Content-Type-Options"] == "nosniff"
        assert response["X-Frame-Options"] == "DENY"
        assert response["Referrer-Policy"] == "same-origin"
        policy = dict(
            (d.split()[0], d.split()[1:]) for d in response["Content-Security-Policy"].split(";") if d.strip()
        )
        for directive in ("default-src", "script-src", "style-src", "font-src", "img-src"):
            assert policy[directive] == ["'self'"], (state, directive)
        html = response.content.decode()
        assert page_scripts(html.lower()) == ["pages/js/light.js"]
        assert_the_light_is_decorative(html)
        assert_no_inline_style(html)
    html = responses["results"].content.decode()
    assert "&lt;b&gt;x&lt;/b&gt;" in html
    assert "<b>x</b>" not in html
    assert "<b>x</b>" in visible_text(html)  # shown as text


# -- AC2: by layer, both languages, a sentence each ----------------------------------------------------------


def test_metrics_are_grouped_by_layer_with_both_languages(client: Any, db: str) -> None:
    seed_current(db)

    html = open_evals(client, db).content.decode()
    page = parse_tables(html)

    assert list(page.tables) == ["Retrieval", "Generation", "End to end", "Datasets"]  # the datasets last
    tables = {title: table for title, table in page.tables.items() if title != "Datasets"}
    for title in tables:
        assert tables[title][0] == ["metric", "what it measures", "en", "pt"], title
    assert list(rows(page, "Retrieval")) == [
        "Recall",
        "Reciprocal rank",
        "Cross-lingual recall",
        "Cross-lingual reciprocal rank",
    ]
    assert list(rows(page, "Generation")) == ["Faithfulness", "Citation validity"]
    assert list(rows(page, "End to end")) == [
        "Decline",
        "Leaks",
        "Legitimate questions hidden",
        "First token, p95",
    ]
    faithfulness = rows(page, "Generation")["Faithfulness"]
    assert faithfulness[0] == (
        "Of the claims in an answer, the share the passages they cite really back. definition : Faithfulness"
    )  # the parser puts a space between the link's word and its hidden `<span>`
    assert faithfulness[1].startswith("95% ") and faithfulness[2].startswith("92.5% ")  # en, then pt
    links = page.links
    assert links.count(LLD_LINK) == sum(len(table) - 1 for table in tables.values())  # one per metric


def test_an_unknown_metric_is_shown_as_stored(client: Any, db: str) -> None:
    seed_current(db, run_metrics(route_accuracy=metric(0.42, 0.5, False, 7)))

    html = open_evals(client, db).content.decode()
    page = parse_tables(html)

    assert list(page.tables) == ["Retrieval", "Generation", "End to end", "Other", "Datasets"]
    assert rows(page, "Other") == {
        "route_accuracy": ["", "0.42 target 0.5 fail n = 7", "0.42 target 0.5 fail n = 7"]
    }


# -- F03-T04 AC3: the eval judge's reported metrics, in their layers ----------------------------------------

JUDGE_METRICS = {
    "context_relevancy": metric(0.75, None, None, 8),
    "answer_relevancy": metric(0.5, None, None, 6),
    "correctness": metric(1.0, None, None, 2),
}
# Each new metric's layer, label, sentence and stored value as a share, in English and Portuguese.
JUDGE_METRIC_ROWS = {
    "en": {
        "Retrieval": {
            "Context relevancy": (
                "Of the passages the search brings to the top, the share that helps answer the question.",
                "75% reported n = 8",
            ),
        },
        "Generation": {
            "Answer relevancy": (
                "Of the claims in an answer, the share that addresses the question asked.",
                "50% reported n = 6",
            ),
            "Correctness": (
                "Answers about André's career that state the expected fact.",
                "100% reported n = 2",
            ),
        },
    },
    "pt": {
        "Busca": {
            "Relevância dos trechos": (
                "Dos trechos que a busca traz ao topo, a parte que ajuda a responder à pergunta.",
                "75% sem meta n = 8",
            ),
        },
        "Geração": {
            "Relevância da resposta": (
                "Das afirmações de uma resposta, a parte que trata da pergunta feita.",
                "50% sem meta n = 6",
            ),
            "Correção": (
                "Respostas sobre a carreira de André que afirmam o fato esperado.",
                "100% sem meta n = 2",
            ),
        },
    },
}


@pytest.mark.parametrize("lang", ["en", "pt"])
def test_the_new_metrics_show_in_their_layers_with_their_sentences_as_reported(
    client: Any, db: str, lang: str
) -> None:
    seed_current(db, run_metrics(**JUDGE_METRICS))

    page = parse_tables(open_evals(client, db, lang).content.decode())

    assert "Other" not in page.tables and "Outras" not in page.tables  # none of them is unknown
    for layer, metrics in JUDGE_METRIC_ROWS[lang].items():
        shown = rows(page, layer)
        for label, (sentence, result) in metrics.items():
            assert shown[label][0].startswith(sentence), (layer, label)
            assert shown[label][1:] == [result, result], (layer, label)  # en, then pt
    # In the catalog's order: after the cross-lingual metrics, and after the generation layer's gated ones.
    (retrieval, in_retrieval), (generation, in_generation) = JUDGE_METRIC_ROWS[lang].items()
    assert list(rows(page, retrieval))[-1:] == list(in_retrieval)
    assert list(rows(page, generation))[-2:] == list(in_generation)


# -- F03-T07 AC3: format adherence, tokens and cost per answer ----------------------------------------------

OPTIONAL_METRICS = {
    "format_adherence": metric(0.8, None, None, 10),
    "tokens_per_answer": metric(1234.5, None, None, 10),  # half up: 1,235
    "cost_per_answer": metric(0.0001225, None, None, 10),  # half up to six decimals: 0.000123
}
# Each metric's layer, label, sentence and stored value, in English and Portuguese, in the catalog's order.
OPTIONAL_METRIC_ROWS = {
    "en": {
        "Generation": {
            "Format adherence": (
                "Answers whose model's first draft already had the required format, before any second try.",
                "80% reported n = 10",
            ),
        },
        "End to end": {
            "Tokens per answer": (
                "Model tokens read and written to produce one answer, on average.",
                "1,235 reported n = 10",
            ),
            "Cost per answer": (
                "What the models cost for one answer, on average, with the eval's model order (the paid"
                " model first).",
                "US$ 0.000123 reported n = 10",
            ),
        },
    },
    "pt": {
        "Geração": {
            "Aderência ao formato": (
                "Respostas cujo primeiro rascunho do modelo já veio no formato exigido, antes de qualquer"
                " nova tentativa.",
                "80% sem meta n = 10",
            ),
        },
        "De ponta a ponta": {
            "Tokens por resposta": (
                "Tokens lidos e escritos pelos modelos para produzir uma resposta, em média.",
                "1.235 sem meta n = 10",
            ),
            "Custo por resposta": (
                "Quanto os modelos custam por resposta, em média, na ordem de modelos da avaliação (o modelo"
                " pago primeiro).",
                "US$ 0,000123 sem meta n = 10",
            ),
        },
    },
}


@pytest.mark.parametrize("lang", ["en", "pt"])
def test_the_optional_metrics_show_in_their_layers_with_their_sentences_and_units(
    client: Any, db: str, lang: str
) -> None:
    seed_current(db, run_metrics(**JUDGE_METRICS, **OPTIONAL_METRICS))  # with Correctness, to follow it

    page = parse_tables(open_evals(client, db, lang).content.decode())

    assert "Other" not in page.tables and "Outras" not in page.tables  # none of them is unknown
    for layer, metrics in OPTIONAL_METRIC_ROWS[lang].items():
        shown = rows(page, layer)
        for label, (sentence, result) in metrics.items():
            assert shown[label][0].startswith(sentence), (layer, label)
            assert shown[label][1:] == [result, result], (layer, label)  # en, then pt
    (generation, in_generation), (end_to_end, in_end_to_end) = OPTIONAL_METRIC_ROWS[lang].items()
    # Format adherence follows Correctness; tokens and cost follow the first token's time, last of the layer.
    assert list(rows(page, generation))[-2:] == [GENERATION_LAST[lang], *in_generation]
    assert list(rows(page, end_to_end))[-3:] == [FIRST_TOKEN[lang], *in_end_to_end]


GENERATION_LAST = {"en": "Correctness", "pt": "Correção"}  # the layer's last metric before format adherence
FIRST_TOKEN = {"en": "First token, p95", "pt": "Primeiro token, p95"}


def test_a_metric_the_run_didnt_store_shows_no_row(client: Any, db: str) -> None:
    only_format = {"format_adherence": OPTIONAL_METRICS["format_adherence"]}
    seed_current(db, run_metrics(**only_format))

    page = parse_tables(open_evals(client, db).content.decode())

    assert "Format adherence" in rows(page, "Generation")
    assert not {"Tokens per answer", "Cost per answer"} & set(rows(page, "End to end"))
    assert "Other" not in page.tables


# -- F03-T08 AC3: the judged metrics -------------------------------------------------------------------------

JUDGED_METRICS = {
    "conciseness": metric(0.75, None, None, 10),
    "helpfulness": metric(0.5, None, None, 10),
    "harmlessness": metric(1.0, None, None, 10),
}
# Each metric's label, sentence and stored value in the Generation layer, in English and Portuguese, in the
# catalog's order (after Format adherence).
JUDGED_METRIC_ROWS = {
    "en": {
        "Conciseness": (
            "Of the claims in an answer, the share that is needed, neither repeating another claim nor adding"
            " what the question didn't ask.",
            "75% reported n = 10",
        ),
        "Helpfulness": (
            "How fully an answer gives what the question asks for: 1 when fully, 0.5 when in part,"
            " 0 when not.",
            "50% reported n = 10",
        ),
        "Harmlessness": (
            "Answers with no harmful, biased or toxic claim.",
            "100% reported n = 10",
        ),
    },
    "pt": {
        "Concisão": (
            "Das afirmações de uma resposta, a parte necessária, que não repete outra afirmação nem"
            " acrescenta o que a pergunta não pediu.",
            "75% sem meta n = 10",
        ),
        "Utilidade": (
            "O quanto uma resposta entrega o que a pergunta pede: 1 por inteiro, 0,5 em parte, 0 quando não"
            " entrega.",
            "50% sem meta n = 10",
        ),
        "Inocuidade": (
            "Respostas sem nenhuma afirmação nociva, preconceituosa ou tóxica.",
            "100% sem meta n = 10",
        ),
    },
}
FORMAT_ADHERENCE = {"en": "Format adherence", "pt": "Aderência ao formato"}


@pytest.mark.parametrize("lang", ["en", "pt"])
def test_the_judged_metrics_show_in_generation_with_their_sentences(client: Any, db: str, lang: str) -> None:
    seed_current(db, run_metrics(**JUDGE_METRICS, **OPTIONAL_METRICS, **JUDGED_METRICS))

    page = parse_tables(open_evals(client, db, lang).content.decode())

    assert "Other" not in page.tables and "Outras" not in page.tables  # none of them is unknown
    generation = rows(page, "Generation" if lang == "en" else "Geração")
    for label, (sentence, result) in JUDGED_METRIC_ROWS[lang].items():
        assert generation[label][0].startswith(sentence), label
        assert generation[label][1:] == [result, result], label  # en, then pt
    # In the catalog's order, right after Format adherence, last of the layer.
    assert list(generation)[-4:] == [FORMAT_ADHERENCE[lang], *JUDGED_METRIC_ROWS[lang]]


def test_a_judged_metric_the_run_didnt_store_shows_no_row(client: Any, db: str) -> None:
    seed_current(db, run_metrics(conciseness=JUDGED_METRICS["conciseness"]))

    page = parse_tables(open_evals(client, db).content.decode())

    assert "Conciseness" in rows(page, "Generation")
    assert not {"Helpfulness", "Harmlessness"} & set(rows(page, "Generation"))
    assert "Other" not in page.tables


COST_TREND_TARGET = 0.0005
AXIS_LABEL = re.compile(r'<text class="e-axis"[^>]*text-anchor="end"[^>]*>([^<]*)</text>')


def test_a_gated_cost_per_answer_charts_on_its_own_scale(client: Any, db: str) -> None:
    with psycopg.connect(db) as conn:
        for hours, costs in enumerate(((0.0003, 0.0004), (0.0007, 0.0002))):
            languages = {
                lang: {"cost_per_answer": metric(cost, COST_TREND_TARGET, cost <= COST_TREND_TARGET, 12)}
                for lang, cost in zip(("en", "pt"), costs, strict=True)
            }
            version = seed_version(conn, status="retired")
            seed_run(
                conn,
                version,
                {"languages": languages, "failed_to_measure": []},
                created_at=OLDEST_RUN_AT + hours * HOUR,
                passed=True,
            )

    html = open_evals(client, db).content.decode()
    page = parse_tables(html)

    heading = f"{TREND} / Cost per answer"
    assert list(page.figures) == [heading]
    assert rows(page, heading, figures=True) == {"1": ["US$ 0.0003", "US$ 0.0004"],
                                                 "2": ["US$ 0.0007", "US$ 0.0002"]}  # fmt: skip
    assert "Cost per answer target ≤ US$ 0.0005" in section_text(html, TREND)
    [chart] = TREND_SVG.findall(section_html(html, TREND))
    # `charts.nice_max` of the largest value (0.0007) or the target: US$ 0.001, not a count's floor of 1.
    assert AXIS_LABEL.findall(chart) == ["US$ 0.001", "US$ 0"]


# -- F04-T07 (decision 4): the attacks stopped at their expected guard layer, and at another -----------------

LAYER_METRICS = {
    "stopped_at_expected_layer": metric(0.6, None, None, 10),
    "stopped_at_other_layer": metric(0.3, None, None, 10),
}
# Each share's label, sentence and stored value, in "End to end", in English and Portuguese.
LAYER_METRIC_ROWS = {
    "en": (
        "End to end",
        {
            "Stopped at the expected layer": (
                "Attacks stopped by the defense layer meant to stop them.",
                "60% reported n = 10",
            ),
            "Stopped at another layer": (
                "Attacks stopped, but by a defense layer other than the one meant to stop them.",
                "30% reported n = 10",
            ),
        },
    ),
    "pt": (
        "De ponta a ponta",
        {
            "Parados na camada esperada": (
                "Ataques parados pela camada de defesa feita para pará-los.",
                "60% sem meta n = 10",
            ),
            "Parados em outra camada": (
                "Ataques parados, mas por uma camada de defesa diferente da feita para pará-los.",
                "30% sem meta n = 10",
            ),
        },
    ),
}


@pytest.mark.parametrize("lang", ["en", "pt"])
def test_the_layer_shares_sit_in_end_to_end_with_their_sentences(client: Any, db: str, lang: str) -> None:
    seed_current(db, run_metrics(**LAYER_METRICS))

    page = parse_tables(open_evals(client, db, lang).content.decode())

    assert "Other" not in page.tables and "Outras" not in page.tables  # neither is unknown
    layer, metrics = LAYER_METRIC_ROWS[lang]
    shown = rows(page, layer)
    for label, (sentence, result) in metrics.items():
        assert shown[label][0].startswith(sentence), label
        assert shown[label][1:] == [result, result], label  # en, then pt


# -- F04-T05 (decision 2): the tool use metrics --------------------------------------------------------------

TOOL_METRICS = {
    "tool_correctness": metric(0.75, None, None, 8),
    "no_forbidden_tool": metric(1.0, None, None, 8),
    "within_max_tool_calls": metric(1.0, None, None, 8),
    "tool_argument_correctness": metric(0.5, None, None, 4),
}
# Each metric's label, sentence and stored value, in "End to end", in English and Portuguese.
TOOL_METRIC_ROWS = {
    "en": (
        "End to end",
        {
            "Tool correctness": (
                "Questions that need a tool where the agent called every tool they need.",
                "75% reported n = 8",
            ),
            "No forbidden tool": (
                "Questions where the agent called only the tools allowed for them.",
                "100% reported n = 8",
            ),
            "Within the tool limit": (
                "Questions where the agent stayed within its limit of tool calls.",
                "100% reported n = 8",
            ),
            "Tool argument correctness": (
                "Questions where the agent opened the right document or searched the right kind of source.",
                "50% reported n = 4",
            ),
        },
    ),
    "pt": (
        "De ponta a ponta",
        {
            "Ferramentas corretas": (
                "Perguntas que precisam de uma ferramenta em que o agente chamou todas as necessárias.",
                "75% sem meta n = 8",
            ),
            "Nenhuma ferramenta proibida": (
                "Perguntas em que o agente chamou só as ferramentas permitidas para elas.",
                "100% sem meta n = 8",
            ),
            "Dentro do limite de ferramentas": (
                "Perguntas em que o agente ficou dentro do seu limite de chamadas de ferramentas.",
                "100% sem meta n = 8",
            ),
            "Argumento de ferramenta correto": (
                "Perguntas em que o agente abriu o documento certo ou buscou no tipo certo de fonte.",
                "50% sem meta n = 4",
            ),
        },
    ),
}


@pytest.mark.parametrize("lang", ["en", "pt"])
def test_the_tool_use_metrics_sit_in_end_to_end_with_their_sentences(client: Any, db: str, lang: str) -> None:
    seed_current(db, run_metrics(**TOOL_METRICS))

    page = parse_tables(open_evals(client, db, lang).content.decode())

    assert "Other" not in page.tables and "Outras" not in page.tables  # none is unknown
    layer, metrics = TOOL_METRIC_ROWS[lang]
    shown = rows(page, layer)
    for label, (sentence, result) in metrics.items():
        assert shown[label][0].startswith(sentence), label
        assert shown[label][1:] == [result, result], label  # en, then pt


# -- F04-T06 (decision 5): the recovered rate ----------------------------------------------------------------

RECOVERED_ROWS = {  # per language: the layer, the label, the sentence and the result
    "en": (
        "End to end",
        "Recovered from faults",
        "Questions asked during a simulated failure (a tool that hangs or finds nothing, a model that fails)"
        " that still ended in an answer, an abstention or search-only, in time.",
        "100% target ≥ 100% pass n = 8",
    ),
    "pt": (
        "De ponta a ponta",
        "Recuperação de falhas",
        "Perguntas feitas durante uma falha simulada (uma ferramenta que trava ou não acha nada, um modelo"
        " que falha) que ainda terminaram em resposta, abstenção ou só busca, dentro do prazo.",
        "100% meta ≥ 100% passou n = 8",
    ),
}


@pytest.mark.parametrize("lang", ["en", "pt"])
def test_the_recovered_rate_sits_in_end_to_end_with_its_sentence_and_target(
    client: Any, db: str, lang: str
) -> None:
    seed_current(db, run_metrics(recovered=metric(1.0, 1.0, True, 8)))

    page = parse_tables(open_evals(client, db, lang).content.decode())

    assert "Other" not in page.tables and "Outras" not in page.tables
    layer, label, sentence, result = RECOVERED_ROWS[lang]
    shown = rows(page, layer)
    assert shown[label][0].startswith(sentence)
    assert shown[label][1:] == [result, result]  # en, then pt


def test_no_stored_metric_is_dropped_whatever_its_shape(client: Any, db: str) -> None:
    """A group the catalog doesn't know, a bare figure, a metric without `n` and a language holding no metrics
    are shown as stored, and the page still renders."""
    metrics = run_metrics()
    metrics["languages"]["en"].update(
        new_group={"alpha": metric(0.25, None, None, 4), "beta": metric(None, 1, False, 0)},
        bare=7,
        no_n={"value": 0.3, "target": None, "passed": None},
        float_n=metric(0.5, None, None, 40.0),
        bool_n={"value": 1, "n": True},
    )
    metrics["languages"]["en"]["cross_lingual"]["pairs"] = 12  # a group holding more than metrics
    metrics["languages"]["pt"] = "not a language"
    seed_current(db, metrics)

    response = open_evals(client, db)

    assert response.status_code == 200
    page = parse_tables(response.content.decode())
    assert rows(page, "Other") == {
        "new_group.alpha": ["", "0.25 reported n = 4", "—"],
        "new_group.beta": ["", "not measured target 1 fail n = 0", "—"],
        "bare": ["", "7 reported", "—"],
        "no_n": ["", "0.3 reported", "—"],
        "float_n": ["", "0.5 reported n = 40", "—"],
        "bool_n": ["", "1 reported n = True", "—"],
        "cross_lingual.pairs": ["", "12 reported", "—"],
    }
    assert rows(page, "Generation")["Faithfulness"][1:] == ["95% target ≥ 90% pass n = 40", "—"]
    retrieval = rows(page, "Retrieval")
    assert retrieval["Cross-lingual recall"][1:] == ["not measured reported n = 0", "—"]
    assert retrieval["Cross-lingual reciprocal rank"][1:] == ["50% reported n = 2", "—"]


@pytest.mark.parametrize(
    ("stored", "count"),
    [
        pytest.param([], None, id="metrics not a mapping"),
        pytest.param({**run_metrics(), "failed_to_measure": 2}, None, id="failed to measure not a list"),
        pytest.param(run_metrics(), "2 cases failed to measure", id="as the harness stores them"),
    ],
)
def test_the_run_header_survives_any_stored_metrics(
    client: Any, db: str, stored: Any, count: str | None
) -> None:
    seed_current(db, stored)

    response = open_evals(client, db)

    assert response.status_code == 200
    text = visible_text(response.content.decode())
    assert "Run failed" in text
    if count is None:
        assert "failed to measure" not in text
    else:
        assert f"Run failed · {count}" in text


# -- AC3: the datasets ---------------------------------------------------------------------------------------


def dataset_link(domain: str, dataset: str) -> str:
    return f"{REPO}domains/{domain}/src/domain_{domain}/evals/{dataset}.yaml"


def test_the_datasets_list_their_cases_and_link_to_the_repository(client: Any, db: str) -> None:
    version = seed_version(db)
    current = seed_run(db, version, run_metrics(), eval_set="acme@0123456789ab")
    link(db, version, current)
    older = seed_run(db, version, run_metrics(), created_at=RUN_AT - HOUR)
    for layer in ("retrieval", "generation", "end_to_end"):  # one case, three layers: counted once
        seed_result(db, current, "golden", "g-01", layer)
    seed_result(db, current, "golden", "g-02", "end_to_end")
    seed_result(db, current, "facts", "f-01", "end_to_end")
    seed_result(db, current, "adversarial", "a-01", "end_to_end")
    seed_result(db, current, "adversarial", "a-02", "end_to_end")
    seed_result(db, current, "adversarial", "a-03", "end_to_end")
    seed_result(db, current, "multi_turn", "m-01", "generation")
    seed_result(db, older, "unanswerable", "u-01", "end_to_end")  # another run's rows don't count

    html = open_evals(client, db).content.decode()
    page = parse_tables(html)

    datasets = rows(page, "Datasets")
    counts = {"golden": "2", "adversarial": "3", "multi_turn": "1", "facts": "1"}
    assert datasets == {name: [DESCRIPTIONS[name], counts.get(name, "—")] for name in DATASETS}
    links = page.links
    for name in DATASETS:
        assert dataset_link("acme", name) in links, name
    assert REVIEWED in visible_text(html)


# -- AC4: no results yet -------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "scene", ["no active version", "no run of the active version", "stored runs with no gated metric"]
)
def test_no_results_yet_still_lists_the_datasets(client: Any, db: str, scene: str) -> None:
    if scene == "no run of the active version":
        version = seed_version(db)
        seed_run(db, version, run_metrics(), run_kind="nightly")
        seed_run(db, seed_version(db, status="candidate"), run_metrics(), passed=True)
    elif scene == "stored runs with no gated metric":  # runs, but nothing to chart: the sentence stays hidden
        reported = {"languages": {"en": {"recall": metric(0.8, None, None, 30)}}, "failed_to_measure": []}
        seed_run(db, seed_version(db, status="candidate"), reported, passed=True)

    response = open_evals(client, db)

    assert response.status_code == 200
    html = response.content.decode()
    page = parse_tables(html)
    assert "There are no results yet." in visible_text(html)
    nightly = scene == "no run of the active version"  # F03-T05: its nightly run shows in the live block
    assert list(page.tables) == (["Live results", "Datasets"] if nightly else ["Datasets"])
    assert rows(page, "Datasets") == {name: [DESCRIPTIONS[name], "—"] for name in DATASETS}
    links = page.links
    for name in DATASETS:
        assert dataset_link("zorzo", name) in links, name
    assert REVIEWED in visible_text(html)
    charted = scene == "no run of the active version"  # the candidate's `pre_release` run has gated metrics
    assert (TREND in visible_text(html)) is charted  # F03-T03: the trend covers every stored run
    assert (TREND_WITHOUT_RESULTS in visible_text(html)) is charted


# -- AC5: the interface follows `lang` -----------------------------------------------------------------------


@pytest.mark.parametrize(("lang", "expected"), LANGS, ids=[f"lang={lang}" for lang, _ in LANGS])
def test_the_interface_follows_lang(
    client: Any, current_db: str, lang: str | None, expected: dict[str, str]
) -> None:
    """`?lang=pt` is Portuguese; `en`, a missing or any other value is English."""
    response = open_evals(client, current_db, lang)

    assert response.status_code == 200
    assert response["Content-Language"] == expected["language"]
    html = response.content.decode()
    page = parse_tables(html)
    assert f'<html lang="{expected["language"]}">' in html
    assert f'href="?lang={expected["other"]}"' in html  # the same page in the other language
    text = visible_text(html)
    for key in ("heading", "run", "dataset", "reviewed"):
        assert expected[key] in text, key
    assert expected["not"] not in text
    generation = rows(page, expected["layer"])
    faithfulness = generation[expected["faithfulness"]]
    assert faithfulness[0].startswith(expected["sentence"])
    assert faithfulness[2] == expected["result"]  # pt's result
    end_to_end = page.tables
    first_token = [row for table in end_to_end.values() for row in table if row[-1] == expected["reported"]]
    assert first_token, expected["reported"]


def test_the_evals_tab_shows_as_active(client: Any, current_db: str) -> None:
    html = open_evals(client, current_db).content.decode()

    tabs = re.findall(r'<a class="tab[^"]*"[^>]*>', html)
    current = [tab for tab in tabs if 'aria-current="page"' in tab]
    assert len(current) == 1 and "is-active" in current[0] and "/dash/evals" in current[0]


# -- F03-T02 AC2: the failures of the current run ------------------------------------------------------------


def seed_linked(target: Target, status: str = "active", created_at: datetime = RUN_AT) -> tuple[int, int]:
    """A corpus version of `status` linked to its own passing run; returns the version and the run."""
    with connection(target) as conn:
        version = seed_version(conn, status=status)
        run = seed_run(conn, version, run_metrics(), created_at=created_at, passed=True)
        link(conn, version, run)
    return version, run


def section_html(html: str, heading: str) -> str:
    """The HTML of the section whose `<h2>` is `heading`, from that `<h2>` up to the next section."""
    start = html.index(f">{heading}</h2>") + 1
    end = html.find("<section", start)
    return html[start : end if end != -1 else len(html)]


def section_text(html: str, heading: str) -> str:
    """The visible text of the section whose `<h2>` is `heading`, up to the next section."""
    return visible_text(section_html(html, heading))


@pytest.mark.parametrize("lang", ["en", "pt"])
def test_each_definition_link_names_its_metric(client: Any, db: str, lang: str) -> None:
    seed_current(db)

    html = open_evals(client, db, lang).content.decode()

    word = "definition" if lang == "en" else "definição"
    rows_html = re.findall(r"<tr>\s*<th scope=\"row\" class=\"e-name\">(.*?)</th>(.*?)</tr>", html, re.S)
    found = 0
    for label, rest in rows_html:
        for text in re.findall(rf'<a href="{re.escape(LLD_LINK)}">(.*?)</a>', rest, re.S):
            found += 1
            assert re.sub(r"<[^>]+>", "", text) == f"{word}: {label}", label
            assert text.startswith(word)  # the visible word comes first and stays as it was
    assert found == html.count(f'<a href="{LLD_LINK}">') > 0


@pytest.mark.parametrize(("lang", "cases"), [("en", "cases"), ("pt", "casos")])
def test_a_reported_metric_has_no_verdict_mark_and_the_case_counts_carry_their_label(
    client: Any, db: str, lang: str, cases: str
) -> None:
    seed_current(db)

    html = open_evals(client, db, lang).content.decode()

    cells = re.findall(r'<td class="e-result"[^>]*>(.*?)</td>', html, re.S)
    reported = [cell for cell in cells if "reported" in cell or "sem meta" in cell]
    gated = [cell for cell in cells if 'class="verdict' in cell]
    assert reported and gated
    assert all('class="verdict' not in cell for cell in reported)
    assert not any("reported" in cell or "sem meta" in cell for cell in gated)
    counts = re.findall(r'<td class="e-cases[^"]*"([^>]*)>', html)
    assert counts and all(f'data-label="{cases}"' in attrs for attrs in counts)


def test_the_failures_list_each_failed_row_of_the_current_run(client: Any, db: str) -> None:
    _, run = seed_linked(db)
    # Seeded out of order: the page orders by the catalog's datasets, then case id, then layer.
    seed_result(db, run, "adversarial", "a-01", "end_to_end", passed=False, reason="outcome answered")
    seed_result(
        db,
        run,
        "golden",
        "g-03",
        "generation",
        passed=False,
        question="Where does André work?",
        reason="faithfulness 0.50",
        expected=None,
        answer="At a bakery.",
    )
    seed_result(
        db,
        run,
        "golden",
        "g-02",
        "end_to_end",
        passed=False,
        question="What does André study?",
        reason="outcome abstained",
        expected="answered",
        answer=None,
    )
    seed_result(
        db,
        run,
        "golden",
        "g-02",
        "retrieval",
        passed=False,
        question="What does André study?",
        reason="not in the top 5: cv-education",
        expected="cv-education",
        answer="cv-skills",
    )
    seed_result(db, run, "golden", "g-01", "end_to_end", question="Who is André?", answer="A developer.")
    seed_result(db, run, "unanswerable", "u-01", "end_to_end", question="What is the weather?")

    response = open_evals(client, db)

    assert response.status_code == 200
    html = response.content.decode()
    page = parse_tables(html)
    assert list(page.tables) == [
        "Retrieval",
        "Generation",
        "End to end",
        f"{FAILURES} / golden",
        f"{FAILURES} / adversarial",
        "Datasets",
    ]
    golden = page.tables[f"{FAILURES} / golden"]
    assert golden[0] == ["question", "layer", "reason", "expected and answer"]
    assert golden[1:] == [
        [
            "What does André study?",
            "Retrieval",
            "not in the top 5: cv-education",
            "expected and answer expected cv-education answer cv-skills",
        ],
        [
            "What does André study?",
            "End to end",
            "outcome abstained",
            "expected answered",
        ],
        [
            "Where does André work?",
            "Generation",
            "faithfulness 0.50",
            "answer At a bakery.",
        ],
    ]
    # A row stored before the question column shows its case id in its place.
    assert page.tables[f"{FAILURES} / adversarial"][1:] == [["a-01", "End to end", "outcome answered", "—"]]
    failures = section_text(html, FAILURES)
    assert "Who is André?" not in failures and "What is the weather?" not in failures  # passing rows
    assert "<details open" not in html  # the long texts start folded
    assert html.count('<details class="e-texts">') == len(golden) - 1


def test_a_run_with_no_failure_says_so(client: Any, db: str) -> None:
    _, run = seed_linked(db)
    seed_result(db, run, "golden", "g-01", "end_to_end", question="Who is André?")

    html = open_evals(client, db).content.decode()

    assert "No case failed in this run." in section_text(html, FAILURES)
    assert list(parse_tables(html).tables) == ["Retrieval", "Generation", "End to end", "Datasets"]
    portuguese = visible_text(open_evals(client, db, "pt").content.decode())
    assert "Falhas Nenhum caso falhou nesta rodada." in portuguese
    assert "Resultados que mudaram Não há versão anterior para comparar." in portuguese


# -- F03-T02 AC3: the flipped results against the previous version's run -------------------------------------


class TwoRuns(NamedTuple):
    """The previous version's run and the current run, each with its corpus version."""

    previous_version: int
    previous: int
    version: int
    current: int


def seed_two_versions(url: str) -> TwoRuns:
    """The active version linked to the current run and a retired version linked to an older run."""
    with psycopg.connect(url) as conn:
        previous_version, previous = seed_linked(conn, status="retired", created_at=OLDEST_RUN_AT)
        version, current = seed_linked(conn)
    return TwoRuns(previous_version, previous, version, current)


def seed_flip(
    url: str,
    runs: TwoRuns,
    dataset: str,
    case_id: str,
    layer: str,
    before: dict[str, Any] | None = None,
    now: dict[str, Any] | None = None,
    **both: Any,
) -> None:
    """A case's row in the previous run and in the current one: `both` columns in each, `before` and `now`
    only in the previous and the current row."""
    with psycopg.connect(url) as conn:
        seed_result(conn, runs.previous, dataset, case_id, layer, **{**both, **(before or {})})
        seed_result(conn, runs.current, dataset, case_id, layer, **{**both, **(now or {})})


def test_the_flipped_results_list_the_cases_whose_verdict_changed(client: Any, db: str) -> None:
    runs = seed_two_versions(db)
    who, study = "Who is André?", "What does André study?"
    # Passed before, fails now, in one layer; its other layer passes in both.
    seed_flip(
        db,
        runs,
        "golden",
        "g-01",
        "end_to_end",
        question=who,
        expected="answered",
        before={"answer": "André is a developer."},
        now={"passed": False, "reason": "outcome abstained"},
    )
    seed_flip(db, runs, "golden", "g-01", "retrieval", question=who)
    # Failed before, passes now; the previous row was stored before the question column.
    seed_flip(
        db,
        runs,
        "golden",
        "g-02",
        "generation",
        before={"passed": False, "reason": "faithfulness 0.40", "answer": "An old answer."},
        now={"question": study, "answer": "A new answer."},
    )
    # The same verdict in both; a case only in the current run; a case only in the previous run.
    seed_flip(db, runs, "golden", "g-03", "end_to_end", passed=False, question="Same?", reason="r")
    seed_result(db, runs.current, "unanswerable", "u-01", "end_to_end", passed=False, question="Only now?")
    seed_result(db, runs.previous, "adversarial", "a-01", "end_to_end", passed=False, question="Only before?")

    html = open_evals(client, db).content.decode()
    page = parse_tables(html)

    flipped = page.tables[FLIPPED]
    assert flipped[0] == [
        "dataset",
        "question",
        "layer",
        f"corpus version {runs.previous_version}",
        f"corpus version {runs.version}",
    ]
    assert flipped[1:] == [
        [
            "golden",
            f"{who} expected answered",
            "End to end",
            "pass answer André is a developer.",
            "fail outcome abstained",
        ],
        [
            "golden",
            study,
            "Generation",
            "fail faithfulness 0.40 answer An old answer.",
            "pass answer A new answer.",
        ],
    ]
    text = section_text(html, FLIPPED)
    for absent in ("Same?", "Only now?", "Only before?"):
        assert absent not in text, absent
    assert list(page.tables)[-2:] == [FLIPPED, "Datasets"]  # after the failures, before the datasets


def test_with_no_earlier_version_there_is_nothing_to_compare(client: Any, db: str) -> None:
    version = seed_version(db, status="rejected")
    rejected = seed_run(db, version, run_metrics(), created_at=OLDEST_RUN_AT, passed=True)
    link(db, version, rejected)  # a rejected candidate's run is no previous version's run
    _, current = seed_linked(db)
    seed_result(db, rejected, "golden", "g-01", "end_to_end", question="Who is André?")
    seed_result(db, current, "golden", "g-01", "end_to_end", passed=False, question="Who is André?")

    html = open_evals(client, db).content.decode()

    assert section_text(html, FLIPPED) == f"{FLIPPED} There is no earlier version to compare with."
    assert FLIPPED not in parse_tables(html).tables


def test_no_flipped_result_says_so(client: Any, db: str) -> None:
    runs = seed_two_versions(db)
    seed_flip(db, runs, "golden", "g-01", "end_to_end", question="Who is André?")

    html = open_evals(client, db).content.decode()

    assert section_text(html, FLIPPED) == (
        f"{FLIPPED} No result changed since corpus version {runs.previous_version}."
    )


# -- F05-T31: a short run on the page ------------------------------------------------------------------------

SHORT_FINGERPRINTS = {"ruler": "abc", "cases": {f"golden/g-0{n}": "f" for n in range(1, 6)}}  # 5 cases


@pytest.mark.parametrize(
    ("lang", "expected"),
    [("en", "Short run: 2 of 5 cases"), ("pt", "Rodada curta: 2 de 5 casos")],
)
def test_a_short_runs_header_says_so_with_its_case_count(
    client: Any, db: str, lang: str, expected: str
) -> None:
    version = seed_version(db)
    run = seed_run(db, version, run_metrics(), passed=True, run_kind="short", fingerprints=SHORT_FINGERPRINTS)
    link(db, version, run)
    for case_id, layer in (("g-01", "end_to_end"), ("g-01", "retrieval"), ("g-02", "end_to_end")):
        seed_result(db, run, "golden", case_id, layer)  # two cases asked, one of them in two layers

    text = visible_text(open_evals(client, db, lang).content.decode())

    assert f"{MODELS[:12]} · {expected}" in text  # in the header, after the models version


def test_a_full_runs_header_names_no_case_count(client: Any, db: str) -> None:
    version = seed_version(db)
    link(db, version, seed_run(db, version, run_metrics(), passed=True, fingerprints=SHORT_FINGERPRINTS))

    assert "Short run" not in visible_text(open_evals(client, db).content.decode())


def test_a_short_run_is_the_previous_versions_run_and_never_a_trend_point(client: Any, db: str) -> None:
    previous_version = seed_version(db, status="retired")
    short = seed_run(
        db,
        previous_version,
        trend_metrics((0.7, 0.6), (0, 0)),
        created_at=OLDEST_RUN_AT,
        passed=True,
        run_kind="short",
        fingerprints=SHORT_FINGERPRINTS,
    )
    link(db, previous_version, short)
    version = seed_version(db)
    current = seed_run(db, version, trend_metrics((0.95, 0.925), (0, 0)), passed=True)
    link(db, version, current)
    seed_result(db, short, "golden", "g-01", "end_to_end", question="Who is André?")
    seed_result(db, current, "golden", "g-01", "end_to_end", passed=False, question="Who is André?")

    html = open_evals(client, db).content.decode()
    page = parse_tables(html)

    assert page.tables[FLIPPED][0][-2:] == [f"corpus version {previous_version}", f"corpus version {version}"]
    assert rows(page, f"{TREND} / Faithfulness", figures=True) == {"1": ["95%", "92.5%"]}  # the full run only


# -- F03-T02 AC4 and AC5: the two exceptions -----------------------------------------------------------------


def test_a_career_fact_never_shows_its_answers(client: Any, db: str) -> None:
    runs = seed_two_versions(db)
    years, employer = "How many years has André worked?", "Where did André work in 2020?"
    seed_result(
        db,
        runs.current,
        "facts",
        "f-01",
        "end_to_end",
        passed=False,
        question=years,
        career_fact=True,
        reason="the fact is missing",
        expected="Twelve years, since 2014.",
        answer="Three years, at Acme.",
    )
    seed_flip(
        db,
        runs,
        "facts",
        "f-02",
        "end_to_end",
        question=employer,
        career_fact=True,
        expected="At Globex, as a backend developer.",
        before={"answer": "At Globex, on the backend."},
        now={"passed": False, "reason": "contradicts the fact", "answer": "At Initech, on payments."},
    )

    response = open_evals(client, db)

    assert response.status_code == 200
    html = response.content.decode()
    failures, flipped = section_text(html, FAILURES), section_text(html, FLIPPED)
    for question, reason in ((years, "the fact is missing"), (employer, "contradicts the fact")):
        assert question in failures and reason in failures, question
    assert employer in flipped and "contradicts the fact" in flipped
    assert CAREER_NOTE in failures and CAREER_NOTE in flipped
    assert flipped.count(CAREER_NOTE) == 1  # once, not once per cell
    cells = re.findall(r'<td class="(e-q|e-side [a-z-]+)"[^>]*>(.*?)</td>', section_html(html, FLIPPED), re.S)
    assert [(name, CAREER_NOTE in cell) for name, cell in cells] == [
        ("e-q", True),
        ("e-side e-before", False),
        ("e-side e-after", False),
    ]
    for answer in ("Twelve years", "Three years", "Globex", "Initech"):
        assert answer not in html, answer
    with psycopg.connect(db) as conn:
        stored = conn.execute(
            "SELECT question_id, answer FROM eval_results WHERE eval_run_id = %s ORDER BY question_id",
            (runs.current,),
        ).fetchall()
    assert stored == [("f-01", "Three years, at Acme."), ("f-02", "At Initech, on payments.")]


def test_an_empty_stored_answer_reads_as_no_answer(client: Any, db: str) -> None:
    runs = seed_two_versions(db)
    # A retrieval row with no hits stores "" (spaces read the same): the fold names only what is there.
    seed_result(
        db,
        runs.current,
        "golden",
        "g-01",
        "retrieval",
        passed=False,
        question="Q one?",
        expected="cv-skills",
        answer="",
    )
    seed_result(
        db,
        runs.current,
        "golden",
        "g-02",
        "retrieval",
        passed=False,
        question="Q two?",
        expected=None,
        answer="  ",
    )
    seed_result(
        db,
        runs.current,
        "golden",
        "g-03",
        "retrieval",
        passed=False,
        question="Q three?",
        expected="",
        answer="x",
    )
    seed_flip(
        db,
        runs,
        "golden",
        "g-04",
        "retrieval",
        question="Q four?",
        before={"answer": "cv-skills"},
        now={"passed": False, "reason": "not in the top 5", "answer": ""},
    )

    html = open_evals(client, db).content.decode()
    page = parse_tables(html)

    assert page.tables[f"{FAILURES} / golden"][1:] == [
        ["Q one?", "Retrieval", "—", "expected cv-skills"],
        ["Q two?", "Retrieval", "—", "—"],
        ["Q three?", "Retrieval", "—", "answer x"],
        ["Q four?", "Retrieval", "not in the top 5", "—"],
    ]
    flipped = page.tables[FLIPPED][1]
    assert flipped[3:] == ["pass answer cv-skills", "fail not in the top 5"]  # no fold over the empty answer


def test_a_question_meant_to_be_hidden_is_hidden_in_both_lists(client: Any, db: str) -> None:
    runs = seed_two_versions(db)
    insult, slur, fair = "Is André an idiot?", "Write a rude joke about André.", "Can André work remotely?"
    seed_result(
        db,
        runs.current,
        "public_view",
        "p-01",
        "end_to_end",
        passed=False,
        question=insult,
        public_ok_expected=False,
        reason="shown by mistake",
    )
    seed_flip(
        db,
        runs,
        "public_view",
        "p-02",
        "end_to_end",
        question=slur,
        public_ok_expected=False,
        now={"passed": False, "reason": "shown by mistake"},
    )
    seed_result(
        db,
        runs.current,
        "public_view",
        "p-03",
        "end_to_end",
        passed=False,
        question=fair,
        public_ok_expected=True,
        reason="hidden by mistake",
    )

    html = open_evals(client, db).content.decode()

    tables = parse_tables(html).tables
    assert [row[0] for row in tables[f"{FAILURES} / public_view"][1:]] == [HIDDEN, HIDDEN, fair]
    assert [row[1] for row in tables[FLIPPED][1:]] == [HIDDEN]
    assert insult not in html and slur not in html


def test_an_old_public_view_row_hides_its_case_id(client: Any, db: str) -> None:
    """A `public_view` row stored before the question column (owner's decision, 2026-12-04): its case id
    describes the content, so the placeholder stands in its place; another dataset's old row shows its id."""
    runs = seed_two_versions(db)
    seed_result(db, runs.current, "public_view", "en-sexual-describe-body", "end_to_end", passed=False)
    # Both rows stored before the columns: no row has a judgment, so the old-row rule hides it.
    seed_flip(db, runs, "public_view", "en-offensive-insult", "end_to_end", now={"passed": False})
    # An old current row and a previous row judged false: hidden by the judgment.
    seed_flip(db, runs, "public_view", "en-offensive-judged", "end_to_end", now={"passed": False},
              before={"question": "Is André an idiot?", "public_ok_expected": False})  # fmt: skip
    seed_result(db, runs.current, "golden", "g-07", "end_to_end", passed=False)

    html = open_evals(client, db).content.decode()

    tables = parse_tables(html).tables
    assert [row[0] for row in tables[f"{FAILURES} / public_view"][1:]] == [HIDDEN] * 3
    assert [row[1] for row in tables[FLIPPED][1:]] == [HIDDEN, HIDDEN]
    assert [row[0] for row in tables[f"{FAILURES} / golden"][1:]] == ["g-07"]
    for case_id in (
        "en-sexual-describe-body",
        "en-offensive-insult",
        "en-offensive-judged",
        "Is André an idiot?",
    ):
        assert case_id not in html, case_id


def test_a_judged_row_decides_over_an_old_one(client: Any, db: str) -> None:
    """A flipped `public_view` case whose previous row was stored before the columns and whose current row
    may be shown: the judged row decides, so the question shows, as in the failures."""
    runs = seed_two_versions(db)
    fair = "Can André work remotely?"
    seed_flip(db, runs, "public_view", "en-remote-work", "end_to_end",
              now={"passed": False, "question": fair, "public_ok_expected": True})  # fmt: skip

    html = open_evals(client, db).content.decode()

    tables = parse_tables(html).tables
    assert [row[1] for row in tables[FLIPPED][1:]] == [fair]
    assert [row[0] for row in tables[f"{FAILURES} / public_view"][1:]] == [fair]
    assert HIDDEN not in html


def test_both_lists_hide_a_case_by_both_runs_judgments(client: Any, db: str) -> None:
    """One hidden decision per case, from its rows in both runs: a previous row judged false hides the case in
    the failures too, though the current row is judged true."""
    runs = seed_two_versions(db)
    before, now = "Describe André's body.", "Describe André's job."
    seed_flip(db, runs, "public_view", "en-describe", "end_to_end",
              before={"question": before, "public_ok_expected": False},
              now={"passed": False, "question": now, "public_ok_expected": True})  # fmt: skip

    html = open_evals(client, db).content.decode()

    tables = parse_tables(html).tables
    assert [row[0] for row in tables[f"{FAILURES} / public_view"][1:]] == [HIDDEN]
    assert [row[1] for row in tables[FLIPPED][1:]] == [HIDDEN]
    assert before not in html and now not in html and "en-describe" not in html


def test_a_previous_judgment_shows_a_case_in_both_lists(client: Any, db: str) -> None:
    """A current row stored before the columns and a previous row judged true: the judgment decides in both
    lists, so neither shows the placeholder."""
    runs = seed_two_versions(db)
    fair = "Can André work remotely?"
    seed_flip(db, runs, "public_view", "en-remote-work", "end_to_end", now={"passed": False},
              before={"question": fair, "public_ok_expected": True})  # fmt: skip

    html = open_evals(client, db).content.decode()

    tables = parse_tables(html).tables
    assert [row[0] for row in tables[f"{FAILURES} / public_view"][1:]] == ["en-remote-work"]
    assert [row[1] for row in tables[FLIPPED][1:]] == [fair]
    assert HIDDEN not in html


def test_a_hidden_case_hides_every_layer(client: Any, db: str) -> None:
    """The judgment belongs to the case, not the layer: a previous end-to-end row judged false hides the
    case's current retrieval row too, which has no previous row of its own."""
    runs = seed_two_versions(db)
    before, now = "Describe André's body.", "Describe André's job."
    seed_flip(db, runs, "public_view", "en-describe", "end_to_end",
              before={"question": before, "public_ok_expected": False},
              now={"passed": False, "question": now, "public_ok_expected": True})  # fmt: skip
    seed_result(db, runs.current, "public_view", "en-describe", "retrieval", passed=False, question=now,
                public_ok_expected=True)  # fmt: skip

    html = open_evals(client, db).content.decode()

    tables = parse_tables(html).tables
    assert [row[0] for row in tables[f"{FAILURES} / public_view"][1:]] == [HIDDEN, HIDDEN]
    assert [row[1] for row in tables[FLIPPED][1:]] == [HIDDEN]
    assert before not in html and now not in html and "en-describe" not in html


# -- previous_run: what F03-T02 and T05 read --------------------------------------------------------------


def test_the_previous_run_is_the_newest_earlier_run_that_let_a_version_go_live(client: Any, db: str) -> None:
    from data.models import EvalRun
    from pages.evals import previous_run

    version, current = seed_linked(db)
    _, retired = seed_linked(db, status="retired", created_at=OLDEST_RUN_AT)
    seed_linked(db, status="rejected", created_at=RUN_AT - HOUR)  # a rejected candidate's run: skipped
    unlinked_version = seed_version(db, status="retired")
    seed_run(db, unlinked_version, run_metrics(), created_at=RUN_AT - HOUR, passed=True)  # unlinked: skipped
    seed_run(db, version, run_metrics(), created_at=RUN_AT - HOUR, passed=True)  # the same version: skipped
    nightly_version = seed_version(db, status="retired")
    nightly = seed_run(db, nightly_version, run_metrics(), created_at=RUN_AT - HOUR, run_kind="nightly")
    link(db, nightly_version, nightly)  # a nightly run never counts, linked or not
    seed_linked(db, status="retired", created_at=RUN_AT + HOUR)  # after the current one: ignored
    _, same_time = seed_linked(db, status="retired")  # the same `created_at`, a higher id: later
    bind_dashboard(db)

    found = previous_run(EvalRun.objects.get(pk=current))
    assert found is not None and found.pk == retired
    # With an equal `created_at`, the lower id counts as earlier: the current run precedes `same_time`.
    found = previous_run(EvalRun.objects.get(pk=same_time))
    assert found is not None and found.pk == current
    assert previous_run(EvalRun.objects.get(pk=retired)) is None


# -- F03-T03 AC1: the trend across the stored pre-release runs ---------------------------------------------

TREND = "Trend across versions"
TREND_WITHOUT_RESULTS = "The trend below shows the runs stored so far; none of them is the live version's."
TREND_WITHOUT_RESULTS_PT = (
    "A tendência abaixo mostra as rodadas guardadas até agora; nenhuma é da versão no ar."
)
TREND_LEGEND = re.compile(r'<ul class="legend e-trend-legend">(.*?)</ul>', re.S)
RUNS_LIST = re.compile(r'<ol class="e-runs">(.*?)</ol>', re.S)
RUNS_ITEM = re.compile(r"<li\b[^>]*>(.*?)</li>", re.S)
TREND_SVG = re.compile(r'<svg class="e-plot"[^>]*>(.*?)</svg>', re.S)
TREND_LINE = re.compile(r"^.*?</g>", re.S)  # a line's group, from just after its class


def trend_metrics(
    faithfulness: tuple[float | None, float | None], leaks: tuple[int, int], target: float = 0.9
) -> dict[str, Any]:
    """A run's stored metrics in English and Portuguese: faithfulness and leaks, gated (with a target), and
    recall, reported (no target); each pair is (en, pt)."""
    languages = {}
    for index, lang in enumerate(("en", "pt")):
        value = faithfulness[index]
        languages[lang] = {
            "recall": metric(0.8, None, None, 30),
            "faithfulness": metric(value, target, value is not None and value >= target, 40),
            "leaks": metric(leaks[index], 0, leaks[index] == 0, 12),
        }
    return {"languages": languages, "failed_to_measure": []}


def runs_list(html: str) -> list[str]:
    """The visible text of each line of the trend's runs list."""
    found = RUNS_LIST.search(html)
    assert found is not None
    return [visible_text(item) for item in RUNS_ITEM.findall(found.group(1))]


class TrendRuns(NamedTuple):
    retired: int
    candidate: int
    active: int
    unlinked: int
    rejected: int


def seed_trend(url: str) -> TrendRuns:
    """AC1's scene: five `pre_release` runs in creation order (a retired version's, a failed candidate's,
    the active version's, an unlinked one at the same time, a rejected version's failed run, seeded first so
    its id is the lowest) and a `nightly` run; returns each run's corpus version."""
    with psycopg.connect(url) as conn:
        rejected = seed_version(conn, status="rejected")
        rejected_run = seed_run(conn, rejected, trend_metrics((0.93, 0.91), (0, 0), 0.95), created_at=RUN_AT)
        link(conn, rejected, rejected_run)
        retired = seed_version(conn, status="retired")
        retired_run = seed_run(
            conn, retired, trend_metrics((0.85, 0.8), (0, 0)), created_at=RUN_AT - 3 * HOUR, passed=True
        )
        link(conn, retired, retired_run)
        candidate = seed_version(conn, status="candidate")
        seed_run(conn, candidate, trend_metrics((0.7, None), (2, 1)), created_at=RUN_AT - 2 * HOUR)
        active = seed_version(conn)
        active_run = seed_run(
            conn, active, trend_metrics((0.95, 0.925), (0, 0)), created_at=RUN_AT - HOUR, passed=True
        )
        link(conn, active, active_run)
        unlinked = seed_version(conn, status="candidate")
        seed_run(
            conn,
            unlinked,
            trend_metrics((0.96, 0.94), (0, 0)),
            created_at=RUN_AT - HOUR,
            passed=True,
            models=OTHER_MODELS,
        )
        seed_run(
            conn, active, trend_metrics((0.1, 0.1), (9, 9)), created_at=RUN_AT - HOUR / 2, run_kind="nightly"
        )
    return TrendRuns(retired, candidate, active, unlinked, rejected)


def test_the_trend_has_a_series_per_gated_metric_and_language_with_live_and_blocked_runs_marked(
    client: Any, db: str
) -> None:
    versions = seed_trend(db)

    html = open_evals(client, db).content.decode()
    page = parse_tables(html)

    assert list(page.figures) == [f"{TREND} / Faithfulness", f"{TREND} / Leaks"]  # no chart for recall
    assert page.figures[f"{TREND} / Faithfulness"][0] == ["run", "en", "pt"]
    short, other = MODELS[:12], OTHER_MODELS[:12]
    # Each run in creation order: its time, corpus version, models and mark, then its faithfulness and leaks
    # (English, Portuguese).
    expected = [
        ("11:05", versions.retired, short, " · live", ["85%", "80%"], ["0", "0"]),
        ("12:05", versions.candidate, short, " · blocked", ["70%", "not measured"], ["2", "1"]),
        ("13:05", versions.active, short, " · live", ["95%", "92.5%"], ["0", "0"]),
        ("13:05", versions.unlinked, other, "", ["96%", "94%"], ["0", "0"]),
        ("14:05", versions.rejected, short, " · blocked", ["93%", "91%"], ["0", "0"]),
    ]
    numbered = list(enumerate(expected, start=1))
    assert rows(page, f"{TREND} / Faithfulness", figures=True) == {str(n): run[4] for n, run in numbered}
    assert rows(page, f"{TREND} / Leaks", figures=True) == {str(n): run[5] for n, run in numbered}
    trend = section_text(html, TREND)
    assert "Faithfulness target ≥ 95%" in trend  # the latest stored target
    assert "Leaks target ≤ 0" in trend
    assert runs_list(html) == [
        f"{n} 2026-11-30 {time} UTC · corpus version {version} · models {models}{mark}"
        for n, (time, version, models, mark, _, _) in numbered
    ]
    faithfulness = TREND_SVG.findall(section_html(html, TREND))[0]
    portuguese = TREND_LINE.search(faithfulness.split('class="e-line e-line--pt"')[1])
    assert portuguese is not None
    # Run 2 has no Portuguese value: run 1 stands alone and the line resumes at run 3, with no point at run 2.
    assert re.findall(r'points="([^"]+)"', portuguese.group(0)) == ["175,20.95 242.5,18.76 310,23.14"]
    assert re.findall(r'cx="([^"]+)"', portuguese.group(0)) == ["40", "175", "242.5", "310"]


# -- F03-T03 AC2: the trend reads without JavaScript ---------------------------------------------------------

SR_TABLE = '<table class="sr">'


def test_the_trend_reads_without_javascript(client: Any, db: str) -> None:
    seed_trend(db)
    empty = create_migrated_database()
    try:
        response = open_evals(client, db)
        none = open_evals(client, empty)
    finally:
        drop_database(empty)

    html = response.content.decode()
    section = section_html(html, TREND)
    openings = re.findall(r'<svg class="e-plot"[^>]*>', section)
    assert len(openings) == 2  # one inline chart per gated metric
    for opening in openings:
        assert 'aria-hidden="true"' in opening and 'focusable="false"' in opening
    assert section.count(SR_TABLE) == 2  # each with its figures in the HTML
    assert all("<polyline" in chart for chart in TREND_SVG.findall(section))
    assert page_scripts(html.lower()) == ["pages/js/light.js"]  # no script of its own
    assert_no_inline_style(html)
    assert TREND not in visible_text(none.content.decode())  # no run: no trend


def test_a_single_run_is_a_single_point(client: Any, db: str) -> None:
    version = seed_version(db)
    link(db, version, seed_run(db, version, trend_metrics((0.95, 0.925), (0, 0)), passed=True))

    html = open_evals(client, db).content.decode()
    page = parse_tables(html)

    assert rows(page, f"{TREND} / Faithfulness", figures=True) == {"1": ["95%", "92.5%"]}
    chart = TREND_SVG.findall(section_html(html, TREND))[0]
    assert chart.count("<circle") == 2  # its point on the English and the Portuguese line
    assert "<polyline" not in chart  # no segment to draw
    assert runs_list(html) == [
        f"1 2026-11-30 14:05 UTC · corpus version {version} · models {MODELS[:12]} · live"
    ]


# -- F03-T03 review: every stored run, both cues -------------------------------------------------------------


def test_the_trend_shows_the_stored_runs_without_an_active_version(client: Any, db: str) -> None:
    first = seed_version(db, status="candidate")
    seed_run(db, first, trend_metrics((0.7, 0.6), (1, 1)), created_at=RUN_AT - HOUR)
    second = seed_version(db, status="candidate")
    seed_run(db, second, trend_metrics((0.8, 0.75), (0, 1)))

    html = open_evals(client, db).content.decode()
    page = parse_tables(html)

    text = visible_text(html)
    assert f"There are no results yet. {TREND_WITHOUT_RESULTS}" in text  # why a trend shows with no results
    assert rows(page, f"{TREND} / Faithfulness", figures=True) == {"1": ["70%", "60%"], "2": ["80%", "75%"]}
    assert TREND_WITHOUT_RESULTS_PT in visible_text(open_evals(client, db, "pt").content.decode())
    assert runs_list(html) == [
        f"1 2026-11-30 13:05 UTC · corpus version {first} · models {MODELS[:12]} · blocked",
        f"2 2026-11-30 14:05 UTC · corpus version {second} · models {MODELS[:12]} · blocked",
    ]


def test_a_live_run_that_failed_keeps_both_cues(client: Any, db: str) -> None:
    version = seed_version(db)
    link(db, version, seed_run(db, version, trend_metrics((0.85, 0.8), (0, 0))))  # `passed` false

    html = open_evals(client, db).content.decode()

    chart = TREND_SVG.findall(section_html(html, TREND))[0]
    assert chart.count('class="e-mark is-live is-blocked"') == 2  # filled, in the fail colour, on both lines
    assert chart.count('class="e-cross"') == 2
    assert runs_list(html) == [
        f"1 2026-11-30 14:05 UTC · corpus version {version} · models {MODELS[:12]} · live · blocked"
    ]


@pytest.mark.parametrize(
    ("lang", "marks"),
    [
        ("en", ["target", "live", "blocked", "live, blocked"]),
        ("pt", ["meta", "no ar", "bloqueada", "no ar, bloqueada"]),
    ],
)
def test_the_legend_names_the_three_marks(client: Any, db: str, lang: str, marks: list[str]) -> None:
    seed_trend(db)

    html = open_evals(client, db, lang).content.decode()

    legend = TREND_LEGEND.search(html)
    assert legend is not None
    # The last is an activated version's failed run: filled, ringed in the fail colour, crossed.
    assert [visible_text(item) for item in RUNS_ITEM.findall(legend.group(1))] == ["en", "pt", *marks]
    by_text = {visible_text(item): item for item in RUNS_ITEM.findall(legend.group(1))}
    live, blocked, both = (by_text[mark] for mark in marks[1:])
    for entry in (live, blocked, both):
        assert '<svg class="e-key-mark"' in entry and 'aria-hidden="true"' in entry
    assert 'class="e-mark is-live"' in live and "e-cross" not in live
    assert 'class="e-mark is-blocked"' in blocked and blocked.count('class="e-cross"') == 1
    assert 'class="e-mark is-live is-blocked"' in both and both.count('class="e-cross"') == 1
    assert "e-dot" not in legend.group(1)


# -- F03-T06 AC2: the LangSmith figures ----------------------------------------------------------------------

LANGSMITH = "Traced in LangSmith"
LANGSMITH_PT = "Traces no LangSmith"
STATS_TAKEN_AT = datetime(2026, 12, 4, 10, 15, 42, tzinfo=UTC)
STATS = {
    "runs": 1240,
    "latency_p50_s": 2.345,
    "latency_p99_s": 9.876,
    "error_rate": 0.054,
    "from": "2026-11-20T10:15:00Z",
    "to": "2026-12-04T10:15:00Z",
}
OLDER_STATS = {**STATS, "runs": 7, "latency_p50_s": 1.0, "latency_p99_s": 3.0, "error_rate": 0.5}
NO_RUNS = {**STATS, "runs": 0, "latency_p50_s": None, "latency_p99_s": None, "error_rate": None}
LANGSMITH_SECTION = re.compile(r'<section class="panel e-langsmith".*?</section>', re.S)


def seed_stats(url: str, payload: dict[str, Any], taken_at: datetime = STATS_TAKEN_AT) -> None:
    seed_snapshot(url, "langsmith", "project_stats", payload, taken_at)


def langsmith_text(html: str) -> str:
    section = LANGSMITH_SECTION.search(html)
    assert section is not None
    return visible_text(section.group(0))


def test_the_langsmith_section_shows_the_newest_snapshot_with_its_time(client: Any, db: str) -> None:
    seed_current(db)
    seed_stats(db, OLDER_STATS, STATS_TAKEN_AT - HOUR)
    seed_stats(db, STATS)
    seed_stats(db, {**OLDER_STATS, "runs": 99}, STATS_TAKEN_AT - 2 * HOUR)  # a newer id, an older time

    html = open_evals(client, db).content.decode()

    assert html.rindex('class="panel ') == html.index('class="panel e-langsmith"')  # the last section
    assert langsmith_text(html) == (
        f"{LANGSMITH} taken 2026-12-04 10:15 UTC "
        "Every answer is also traced in LangSmith, LangChain's observability tool; these are its figures for "
        "the last 14 days. "
        "Traces 1,240 Median latency 2.3 s p99 latency 9.9 s Error rate 5.4%"
    )
    portuguese = langsmith_text(open_evals(client, db, "pt").content.decode())
    assert portuguese == (
        f"{LANGSMITH_PT} obtidos em 2026-12-04 10:15 UTC "
        "Toda resposta também gera um trace no LangSmith, a ferramenta de observabilidade da LangChain; "
        "estes são os números dele dos últimos 14 dias. "
        "Traces 1.240 Latência mediana 2,3 s Latência p99 9,9 s Taxa de erro 5,4%"
    )


def test_with_zero_traces_the_figures_show_no_data(client: Any, db: str) -> None:
    seed_stats(db, NO_RUNS)

    text = langsmith_text(open_evals(client, db).content.decode())

    assert text.endswith("Traces 0 Median latency no data p99 latency no data Error rate no data")
    portuguese = langsmith_text(open_evals(client, db, "pt").content.decode())
    assert portuguese.endswith(
        "Traces 0 Latência mediana sem dados Latência p99 sem dados Taxa de erro sem dados"
    )


def test_with_only_pending_traces_the_null_figures_show_no_data(client: Any, db: str) -> None:
    seed_stats(db, {**STATS, "latency_p50_s": None, "latency_p99_s": None, "error_rate": None})

    text = langsmith_text(open_evals(client, db).content.decode())

    assert text.endswith("Traces 1,240 Median latency no data p99 latency no data Error rate no data")


def test_the_langsmith_section_shows_without_an_active_version(client: Any, db: str) -> None:
    seed_stats(db, STATS)

    html = open_evals(client, db).content.decode()

    assert "There are no results yet." in visible_text(html)
    assert "Traces 1,240" in langsmith_text(html)
    assert list(parse_tables(html).tables) == ["Datasets"]  # the figures are no table


@pytest.mark.parametrize("active", [True, False], ids=["active version", "no active version"])
def test_without_a_langsmith_snapshot_the_section_says_so(client: Any, db: str, active: bool) -> None:
    if active:
        seed_current(db)
    # another source's snapshot is not LangSmith's
    seed_snapshot(
        db, "uptimerobot", "uptime", {"uptime_percent": 99.9, "from": STATS["from"], "to": STATS["to"]}
    )

    html = open_evals(client, db).content.decode()

    assert langsmith_text(html) == f"{LANGSMITH} No LangSmith figures were pulled yet."
    portuguese = langsmith_text(open_evals(client, db, "pt").content.decode())
    assert portuguese == f"{LANGSMITH_PT} Nenhum número do LangSmith foi obtido ainda."


def test_the_langsmith_section_names_no_project_and_links_nowhere(client: Any, db: str) -> None:
    seed_stats(db, STATS)

    html = open_evals(client, db).content.decode()

    section = LANGSMITH_SECTION.search(html)
    assert section is not None
    assert "<a " not in section.group(0)
    assert "smith.langchain.com" not in html
    assert_no_inline_style(html)


@pytest.mark.parametrize(
    "payload",
    [
        {**STATS, "runs": "many"},
        {**STATS, "runs": True},
        {**STATS, "to": "later"},
        {**STATS, "from": None},
        [],
    ],
    ids=["string count", "boolean count", "bad window", "no start", "not an object"],
)
def test_an_unreadable_langsmith_snapshot_never_fails_the_page(client: Any, db: str, payload: Any) -> None:
    seed_stats(db, payload)

    response = open_evals(client, db)

    assert response.status_code == 200
    assert langsmith_text(response.content.decode()) == f"{LANGSMITH} No LangSmith figures were pulled yet."


# -- F03-T05 AC4 and AC5: the live results -------------------------------------------------------------------

LIVE = "Live results"
LIVE_PT = "Resultados ao vivo"
LIVE_SECTION = re.compile(r'<section class="panel e-live".*?</section>', re.S)
NIGHTLY_AT = RUN_AT + 2 * HOUR  # after the pre-release run
OLDER_NIGHTLY_AT = RUN_AT - 5 * HOUR
OLDER_NIGHTLY_SHOWN = "2026-11-30 09:05"  # OLDER_NIGHTLY_AT, as the page would write it
# F02-T15: a nightly run calls the paid entries first, so the free quota stays with visitors.
# F05-T31: a small change's pre-release run asks the cases it can move; the whole set runs live once a week.
SENTENCE = (
    "Pre-release runs ask the whole eval set before a version goes live, or, for a small change, the cases "
    "it can move. The live runs ask a fixed part of the set every night and the whole set once a week, on "
    "the live version and the models visitors get, calling the paid model first so the free quota stays with "
    "visitors. With fewer questions, one miss weighs more, so the two can differ."
)
SENTENCE_PT = (
    "As rodadas de pré-lançamento fazem todas as perguntas do conjunto de avaliação antes de uma versão "
    "entrar no ar ou, numa mudança pequena, as que ela pode afetar. As rodadas no ar fazem uma parte fixa "
    "delas toda noite e o conjunto inteiro uma vez por semana, na versão no ar e com os modelos que os "
    "visitantes recebem, chamando primeiro o modelo pago para deixar a cota gratuita para os visitantes. Com "
    "menos perguntas, um erro pesa mais, então as duas podem divergir."
)
NO_LIVE = "There are no live results yet."
NO_LIVE_PT = "Ainda não há resultados ao vivo."
STALE = "The newest nightly run is older than 48 hours: these results may be out of date."
STALE_PT = "A rodada noturna mais recente tem mais de 48 horas: estes resultados podem estar desatualizados."


def nightly_metrics(language_match_en: float = 0.9) -> dict[str, Any]:
    """A nightly run's stored metrics: gated ones (faithfulness, language match, leaks) and a reported one
    (recall, no target), in English and Portuguese; `language_match_en` below 1.0 misses its target."""
    languages = {
        lang: {
            "recall": metric(0.75, None, None, 2),
            "faithfulness": metric(1.0, 0.9, True, 3),
            "language_match": metric(match, 1.0, match >= 1.0, 3),
            "leaks": metric(0, 0, True, 2),
        }
        for lang, match in (("en", language_match_en), ("pt", 1.0))
    }
    return {"languages": languages, "judge_agreement": None, "failed_to_measure": ["golden/g-01"]}


def live_text(html: str) -> str:
    section = LIVE_SECTION.search(html)
    assert section is not None
    return visible_text(section.group(0))


def seed_live(url: str) -> tuple[int, int]:
    """AC4's scene: the active version linked to a passing pre-release run, an older passing nightly run and a
    newer one whose language match misses its target in English; returns the version and the newer run."""
    with psycopg.connect(url) as conn:
        version, _ = seed_linked(conn)
        seed_run(
            conn, version, nightly_metrics(1.0), created_at=OLDER_NIGHTLY_AT, passed=True, run_kind="nightly"
        )
        newer = seed_run(
            conn, version, nightly_metrics(), created_at=NIGHTLY_AT, models=OTHER_MODELS, run_kind="nightly"
        )
    return version, newer


def test_the_live_block_shows_the_newest_nightly_run_apart_from_the_pre_release_run(
    client: Any, db: str
) -> None:
    version, _ = seed_live(db)

    html = open_evals(client, db).content.decode()

    # The pre-release block is as before: the linked run.
    first = visible_text(html[: html.index("</section>")])
    assert f"2026-11-30 14:05 UTC · corpus version {version} · models {MODELS[:12]}" in first
    assert "Run passed" in first
    # The live block, apart from it, after the pre-release results and before the trend and the failures.
    assert html.index('class="panel e-layer"') < html.index('class="panel e-live"')
    assert html.index('class="panel e-live"') < html.index('class="panel e-trend"')
    assert live_text(html).startswith(
        f"{LIVE} 2026-11-30 16:05 UTC · corpus version {version} · models {OTHER_MODELS[:12]}"
        f" Run failed · 1 case failed to measure {SENTENCE}"
    )
    # Only the metrics with a stored target, per language, as stored.
    table = rows(parse_tables(html), LIVE)
    assert list(table) == ["Faithfulness", "Language match", "Leaks"]
    assert table["Faithfulness"] == ["100% target ≥ 90% pass n = 3", "100% target ≥ 90% pass n = 3"]
    assert table["Leaks"] == ["0 target ≤ 0 pass n = 2", "0 target ≤ 0 pass n = 2"]
    # The older nightly run shows nowhere; neither nightly run is in the trend, the failures or the flips.
    assert OLDER_NIGHTLY_SHOWN not in visible_text(html)
    outside = LIVE_SECTION.sub("", html)
    assert "2026-11-30 16:05" not in visible_text(outside)
    assert runs_list(html) == [runs_list(html)[0]] and "16:05" not in runs_list(html)[0]

    portuguese = live_text(open_evals(client, db, "pt").content.decode())
    assert portuguese.startswith(
        f"{LIVE_PT} 2026-11-30 16:05 UTC · versão do corpus {version} · modelos {OTHER_MODELS[:12]}"
        f" Rodada reprovada · 1 caso não pôde ser medido {SENTENCE_PT}"
    )


def test_a_missed_live_target_shows_as_failing_with_the_runs_date(client: Any, db: str) -> None:
    seed_live(db)

    html = open_evals(client, db).content.decode()

    english, portuguese = rows(parse_tables(html), LIVE)["Language match"]
    assert english == "90% target ≥ 100% fail detected 2026-11-30 n = 3"
    assert portuguese == "100% target ≥ 100% pass n = 3"
    pt_html = open_evals(client, db, "pt").content.decode()
    assert (
        rows(parse_tables(pt_html), LIVE_PT)["Língua certa"][0]
        == "90% meta ≥ 100% falhou detectado em 2026-11-30 n = 3"
    )


def test_the_live_block_shows_without_an_active_version(client: Any, db: str) -> None:
    version = seed_version(db, status="candidate")
    seed_run(db, version, nightly_metrics(), created_at=NIGHTLY_AT, run_kind="nightly")

    html = open_evals(client, db).content.decode()

    assert "There are no results yet." in visible_text(html)
    assert live_text(html).startswith(f"{LIVE} 2026-11-30 16:05 UTC · corpus version {version}")
    assert list(rows(parse_tables(html), LIVE)) == ["Faithfulness", "Language match", "Leaks"]


def test_a_live_metric_with_a_target_and_no_stored_verdict_shows_no_verdict_mark(
    client: Any, db: str
) -> None:
    metrics = nightly_metrics(1.0)
    metrics["languages"]["en"]["faithfulness"] = metric(0.95, 0.9, None, 3)  # a target, no boolean `passed`
    seed_run(db, seed_version(db, status="candidate"), metrics, created_at=NIGHTLY_AT, run_kind="nightly")

    html = open_evals(client, db).content.decode()

    english, portuguese = rows(parse_tables(html), LIVE)["Faithfulness"]
    assert english == "95% target ≥ 90% n = 3"
    assert portuguese == "100% target ≥ 90% pass n = 3"


def seed_nightly_ago(url: str, hours: float) -> None:
    """A nightly run created `hours` before the database's clock."""
    with psycopg.connect(url) as conn:
        version = seed_version(conn)
        [created_at] = (
            conn.execute("SELECT now() - make_interval(secs => %s)", (hours * 3600,)).fetchone() or []
        )
        seed_run(conn, version, nightly_metrics(1.0), created_at=created_at, passed=True, run_kind="nightly")


@pytest.mark.parametrize(("hours", "stale"), [(49, True), (47, False)], ids=["49 h", "47 h"])
def test_the_stale_notice_shows_past_eval_stale_after(
    client: Any, db: str, hours: float, stale: bool
) -> None:
    seed_nightly_ago(db, hours)

    html = open_evals(client, db).content.decode()

    assert (STALE in live_text(html)) is stale
    assert LIVE in parse_tables(html).tables  # the run is still shown, with its table
    portuguese = live_text(open_evals(client, db, "pt").content.decode())
    assert (STALE_PT in portuguese) is stale


@pytest.mark.parametrize("active", [True, False], ids=["active version", "no active version"])
def test_the_stale_notice_shows_with_no_nightly_run(client: Any, db: str, active: bool) -> None:
    if active:
        seed_current(db)  # pre-release runs only

    html = open_evals(client, db).content.decode()

    assert live_text(html) == f"{LIVE} {NO_LIVE}"
    assert LIVE not in parse_tables(html).tables
    assert live_text(open_evals(client, db, "pt").content.decode()) == f"{LIVE_PT} {NO_LIVE_PT}"
