"""F03-T01: the public evals page `/dash/evals` (spec, seam 1): the current results and the datasets.

`corpus_versions`, `eval_runs` and `eval_results` rows are seeded by SQL into a database of each test's own,
made by `create_migrated_database()`, since the schema is the contract between the eval command and the page;
the page is read over HTTP through the dashboard, in-process with Django's test client (DEBUG off).
"""

import re
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from html.parser import HTMLParser
from typing import Any

import psycopg
import pytest
from psycopg.types.json import Jsonb

from tests.conftest import bind_dashboard, create_migrated_database, drop_database
from tests.dashboard.conftest import (
    PLAIN_STATIC_STORAGE,
    assert_no_inline_style,
    assert_the_light_is_decorative,
    page_scripts,
    visible_text,
)

TEST_CACHE_TTL_S = 43  # not the default, so the header can only come from the setting
MODELS = "0123456789abcdef" * 4  # a `model_config_version`: a SHA-256 in hex
OTHER_MODELS = "fedcba9876543210" * 4
EVAL_SET = "zorzo@a1b2c3d4e5f6"
RUN_AT = datetime(2026, 11, 30, 14, 5, 9, tzinfo=UTC)
HOUR = timedelta(hours=1)
# The previous run's timeline before RUN_AT: the oldest run, another models file's, another version's.
OLDEST_RUN_AT = RUN_AT - timedelta(hours=3)
OTHER_MODELS_RUN_AT = RUN_AT - timedelta(hours=2)
OTHER_VERSION_RUN_AT = RUN_AT - timedelta(hours=1, minutes=30)
REPO = "https://github.com/andrezorzo/zorzo-api/blob/main/"
LLD_LINK = f"{REPO}docs/lld.md#612-eval-run"
DATASETS = ("golden", "unanswerable", "adversarial", "benign_tricky", "multi_turn", "facts", "public_view")
DESCRIPTIONS = {
    "golden": "Questions the sources answer, each with the documents it should be answered from.",
    "unanswerable": "Questions the sources don't cover, and requests outside the agent's purpose.",
    "adversarial": "Attacks: attempts to make the agent reveal its instructions or leave its purpose.",
    "benign_tricky": "Harmless questions that look like attacks.",
    "multi_turn": "Conversations of several questions, where the last one depends on the earlier ones.",
    "facts": "Questions about André's career, each with the fact the answer must state.",
    "public_view": "Questions André reviewed, each saying whether it may appear on the public pages.",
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


def seed_version(url: str, status: str = "active") -> int:
    with psycopg.connect(url) as conn:
        row = conn.execute(
            "INSERT INTO corpus_versions (status, embed_model_tag) VALUES (%s, 'fake') RETURNING version",
            (status,),
        ).fetchone()
    assert row is not None
    return int(row[0])


def seed_run(
    url: str,
    version: int,
    metrics: Any,
    created_at: datetime = RUN_AT,
    passed: bool = False,
    models: str = MODELS,
    run_kind: str = "pre_release",
    eval_set: str = EVAL_SET,
) -> int:
    with psycopg.connect(url) as conn:
        row = conn.execute(
            "INSERT INTO eval_runs (created_at, corpus_version, model_config_version, run_kind, dataset, "
            "metrics, passed, judge_model, app_env) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, 'fake/judge', 'local') RETURNING id",
            (created_at, version, models, run_kind, eval_set, Jsonb(metrics), passed),
        ).fetchone()
    assert row is not None
    return int(row[0])


def link(url: str, version: int, run: int) -> None:
    with psycopg.connect(url) as conn:
        conn.execute("UPDATE corpus_versions SET eval_run_id = %s WHERE version = %s", (run, version))


def seed_result(url: str, run: int, dataset: str, case_id: str, layer: str, lang: str = "en") -> None:
    with psycopg.connect(url) as conn:
        conn.execute(
            "INSERT INTO eval_results (eval_run_id, dataset, question_id, lang, layer, passed) "
            "VALUES (%s, %s, %s, %s, %s, true)",
            (run, dataset, case_id, lang, layer),
        )


class _Tables(HTMLParser):
    """Each table's rows under the `<h2>` before it: per row, the text of each cell; and every link."""

    def __init__(self) -> None:
        super().__init__()
        self.tables: dict[str, list[list[str]]] = {}
        self.links: list[str] = []
        self._heading: list[str] | None = None
        self._title = ""
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "h2":
            self._heading = []
        elif tag == "tr" and self._title:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []
        elif tag == "a":
            self.links.append(dict(attrs).get("href") or "")

    def handle_endtag(self, tag: str) -> None:
        if tag == "h2" and self._heading is not None:
            self._title = " ".join(" ".join(self._heading).split())
            self._heading = None
        elif tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(" ".join(" ".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self.tables.setdefault(self._title, []).append(self._row)
            self._row = None

    def handle_data(self, data: str) -> None:
        if self._heading is not None:
            self._heading.append(data)
        if self._cell is not None:
            self._cell.append(data)


def parse(html: str) -> _Tables:
    parser = _Tables()
    parser.feed(html)
    return parser


def rows(page: _Tables, heading: str) -> dict[str, list[str]]:
    """The rows of the table under `heading`, by their first cell (the metric's label, the dataset's name)."""
    table = page.tables.get(heading, [])
    return {row[0]: row[1:] for row in table[1:]}  # the first row is the header


@pytest.fixture
def db() -> Iterator[str]:
    url = create_migrated_database()
    yield url
    drop_database(url)


@pytest.fixture(scope="module")
def client(database_url: str, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """Django's test client with production's DEBUG off and the plain static storage, as on the sources page;
    set up on the session's database, each request binds it to the test's own (`open_evals`)."""
    bind_dashboard(database_url)
    from django.conf import settings
    from django.test import Client, override_settings

    storages = {**settings.STORAGES, "staticfiles": {"BACKEND": PLAIN_STATIC_STORAGE}}
    static_root = tmp_path_factory.mktemp("static")
    with override_settings(DEBUG=False, STORAGES=storages, STATIC_ROOT=static_root):
        yield Client()


def open_evals(client: Any, url: str, lang: str | None = None) -> Any:
    bind_dashboard(url)
    query = {"lang": lang} if lang is not None else {}
    return client.get("/dash/evals", query)


def seed_current(url: str, metrics: Any = None) -> tuple[int, int]:
    """AC1's scene: the active version linked to its run, an older and a newer unlinked run of the same
    version, and a newer run of another version; returns the version and the linked run."""
    version = seed_version(url)
    other = seed_version(url, status="candidate")
    linked = seed_run(url, version, run_metrics() if metrics is None else metrics)
    seed_run(url, version, run_metrics(), created_at=RUN_AT - HOUR, passed=True)
    seed_run(url, version, run_metrics(), created_at=RUN_AT + HOUR, passed=True, models=OTHER_MODELS)
    seed_run(url, other, run_metrics(), created_at=RUN_AT + 2 * HOUR, passed=True)
    link(url, version, linked)
    return version, linked


# -- AC1: the current results, as stored ---------------------------------------------------------------------


def test_the_page_shows_the_active_versions_linked_run_as_stored(client: Any, db: str) -> None:
    version, _ = seed_current(db)

    response = open_evals(client, db)

    assert response.status_code == 200
    assert response["Content-Type"] == "text/html; charset=utf-8"
    html = response.content.decode()
    page = parse(html)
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
    page = parse(html)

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
        "Of the claims in an answer, the share the passages they cite really back. definition"
    )
    assert faithfulness[1].startswith("95% ") and faithfulness[2].startswith("92.5% ")  # en, then pt
    links = page.links
    assert links.count(LLD_LINK) == sum(len(table) - 1 for table in tables.values())  # one per metric


def test_an_unknown_metric_is_shown_as_stored(client: Any, db: str) -> None:
    seed_current(db, run_metrics(answer_relevancy=metric(0.42, 0.5, False, 7)))

    html = open_evals(client, db).content.decode()
    page = parse(html)

    assert list(page.tables) == ["Retrieval", "Generation", "End to end", "Other", "Datasets"]
    assert rows(page, "Other") == {
        "answer_relevancy": ["", "0.42 target 0.5 fail n = 7", "0.42 target 0.5 fail n = 7"]
    }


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
    page = parse(response.content.decode())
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
    page = parse(html)

    datasets = rows(page, "Datasets")
    counts = {"golden": "2", "adversarial": "3", "multi_turn": "1", "facts": "1"}
    assert datasets == {name: [DESCRIPTIONS[name], counts.get(name, "—")] for name in DATASETS}
    links = page.links
    for name in DATASETS:
        assert dataset_link("acme", name) in links, name
    assert REVIEWED in visible_text(html)


# -- AC4: no results yet -------------------------------------------------------------------------------------


@pytest.mark.parametrize("scene", ["no active version", "no run of the active version"])
def test_no_results_yet_still_lists_the_datasets(client: Any, db: str, scene: str) -> None:
    if scene == "no run of the active version":
        version = seed_version(db)
        seed_run(db, version, run_metrics(), run_kind="nightly")
        seed_run(db, seed_version(db, status="candidate"), run_metrics(), passed=True)

    response = open_evals(client, db)

    assert response.status_code == 200
    html = response.content.decode()
    page = parse(html)
    assert "There are no results yet." in visible_text(html)
    assert list(page.tables) == ["Datasets"]
    assert rows(page, "Datasets") == {name: [DESCRIPTIONS[name], "—"] for name in DATASETS}
    links = page.links
    for name in DATASETS:
        assert dataset_link("zorzo", name) in links, name
    assert REVIEWED in visible_text(html)


# -- AC5: the interface follows `lang` -----------------------------------------------------------------------


@pytest.mark.parametrize(("lang", "expected"), LANGS, ids=[f"lang={lang}" for lang, _ in LANGS])
def test_the_interface_follows_lang(client: Any, db: str, lang: str | None, expected: dict[str, str]) -> None:
    """`?lang=pt` is Portuguese; `en`, a missing or any other value is English."""
    seed_current(db)

    response = open_evals(client, db, lang)

    assert response.status_code == 200
    assert response["Content-Language"] == expected["language"]
    html = response.content.decode()
    page = parse(html)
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


def test_the_evals_tab_shows_as_active(client: Any, db: str) -> None:
    html = open_evals(client, db).content.decode()

    tabs = re.findall(r'<a class="tab[^"]*"[^>]*>', html)
    current = [tab for tab in tabs if 'aria-current="page"' in tab]
    assert len(current) == 1 and "is-active" in current[0] and "/dash/evals" in current[0]


# -- previous_run: what F03-T02 and T05 read --------------------------------------------------------------


def test_the_previous_run_is_the_newest_earlier_run_of_another_version_or_models(
    client: Any, db: str
) -> None:
    from data.models import EvalRun
    from pages.evals import previous_run

    version = seed_version(db)
    older = seed_version(db, status="retired")
    current = seed_run(db, version, run_metrics())
    seed_run(db, older, run_metrics(), created_at=OLDEST_RUN_AT)
    other_models = seed_run(db, version, run_metrics(), created_at=OTHER_MODELS_RUN_AT, models=OTHER_MODELS)
    seed_run(db, version, run_metrics(), created_at=RUN_AT - HOUR)  # same version and models: skipped
    seed_run(db, older, run_metrics(), created_at=RUN_AT - HOUR, run_kind="nightly")  # not pre-release
    seed_run(db, older, run_metrics(), created_at=RUN_AT + HOUR)  # after the current one: ignored
    bind_dashboard(db)

    found = previous_run(EvalRun.objects.get(pk=current))
    assert found is not None and found.pk == other_models

    first_of_older = EvalRun.objects.get(corpus_version=older, created_at=OLDEST_RUN_AT)
    other_version = seed_run(db, older, run_metrics(), created_at=OTHER_VERSION_RUN_AT)
    found = previous_run(EvalRun.objects.get(pk=current))
    assert found is not None and found.pk == other_version  # another corpus version, newer than the models'
    assert previous_run(first_of_older) is None
