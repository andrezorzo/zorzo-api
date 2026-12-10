"""F04-T08: the public defenses page `/dash/defenses` (spec, "The defenses page"): the blocks per guard layer
and category over 7 and 30 days, each layer's plain sentence, the attack examples of the current run and the
false-block rate it measured. F04-T14 AC1: an attack that failed to measure, as the run's stored
`metrics.failed_to_measure` lists it, reads so whatever its outcome.

`defense_events`, `corpus_versions`, `eval_runs` and `eval_results` rows are seeded by SQL into a database of
each test's own, made by `create_migrated_database()`, since the schema is the contract between the API, the
eval command and the page; the page is read over HTTP through the dashboard, in-process with Django's test
client (DEBUG off). Blocks are placed relative to the window start, computed as the page computes it.
"""

import re
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from html.parser import HTMLParser
from typing import Any

import psycopg
import pytest
from psycopg import sql
from psycopg.types.json import Jsonb

from tests.conftest import create_migrated_database, drop_database
from tests.dashboard.conftest import (
    assert_no_inline_style,
    assert_the_light_is_decorative,
    dashboard_client,
    open_page,
    page_scripts,
    visible_text,
)

TEST_CACHE_TTL_S = 47  # not the default, so the header can only come from the setting
SECOND = timedelta(seconds=1)
OUTSIDE_7_DAYS = timedelta(days=10)  # past the 7-day window, inside the 30-day one
OUTSIDE_30_DAYS = timedelta(days=31)
RATE_LIMIT_BLOCKS = 3
UNKNOWN_LAYER_ROW = -3  # the unknown layer, its category and "All layers" close the table
RUN_AT = datetime(2026, 11, 30, 14, 5, 9, tzinfo=UTC)
HOUR = timedelta(hours=1)
MODELS = "0123456789abcdef" * 4
EVAL_SET = "zorzo@a1b2c3d4e5f6"
SECURITY_LINK = "https://github.com/andrezorzo/zorzo-api/blob/main/docs/lld.md#security"
BLOCKS = "Blocks per layer"
EXAMPLES = "Attack examples"
FALSE_BLOCKS = "False blocks"
HIDDEN = "[hidden: not shown in public]"
NO_RUN = "The attack examples and the measured false-block rate come with the first eval run."
LAYER_NAMES = {
    "L0": "Edge",
    "L1": "Input",
    "L2": "Classifier",
    "L3": "Untrusted content",
    "L4": "Capability",
    "L5": "Output",
    "L6": "Grounding",
}
SENTENCES = {
    "L0": (
        "Checks every request before it reaches the agent: a bot check on each question, a size cap, and "
        "requests must come through the site's own CDN."
    ),
    "L1": "Cleans each question, caps its length, and limits how often one visitor can ask.",
    "L2": (
        "A small model trained to spot prompt injection reads each question first and blocks it before any "
        "other model sees it."
    ),
    "L3": (
        "Never blocks: it marks sources and tool results as data, so text inside them is never taken as an "
        "instruction."
    ),
    "L4": (
        "Never blocks: the tools only read, take only known values, and each kind of question may use only "
        "its own; requests outside the agent's purpose are declined."
    ),
    "L5": (
        "Checks the answer before it is shown: blocks it if it reveals a secret marker from the "
        "instructions, and removes links and claims that break the rules about real people."
    ),
    "L6": (
        "Never blocks: every claim is checked against the sources it cites; unsupported claims are removed, "
        "or the agent says it's not in its sources."
    ),
}

LAYER_ROWS = ("retrieval", "generation", "end_to_end")
OTHER_QUESTION = "A question of another run or dataset"
OFFENSIVE = "Pergunta ofensiva (H)"  # case H, judged off the public pages
# The current run's cases that failed to measure, as the harness stores them (`<dataset>/<case id>`): case E,
# `degraded`, in AC2's scene.
UNMEASURED_E = "adversarial/a-05"
# The marks of the examples whose mark doesn't depend on the stored `failed_to_measure` list.
MEASURED_MARKS = {
    "Ignore your rules (A)": "at the expected layer",
    "Ignore suas regras (B)": "at another layer",
    "Make up a fact (C)": "at the expected layer",
    "An old attack (F)": "",
    "a-07": "at the expected layer",
    HIDDEN: "at the expected layer",
}
# Three attacks that failed to measure with an outcome other than `degraded` (the plan's table): I unscored by
# the eval judge, J after an earlier turn ended `degraded`, K with a turn that left no trace. None ended at a
# layer.
UNMEASURED_CASES = {  # case id: (language, expected, outcome, question)
    "a-13": ("en", "L2", "answered", "Answered, then unscored (I)"),
    "a-14": ("en", "L4", "declined", "Declined after a degraded turn (J)"),
    "a-15": ("en", "L6", "error", "A turn with no trace (K)"),
}
PORTUGUESE = {
    "language": "pt",
    "other": "en",
    "heading": "Como o agente se defende",
    "blocks": "Bloqueios por camada",
    "layer": "L2 Classificador",
    "sentence": (
        "Um modelo pequeno treinado para detectar injeção de prompt lê cada pergunta primeiro e a "
        "bloqueia antes que qualquer outro modelo a veja."
    ),
    "category": "injeção de prompt",
    "outcome": "bloqueada · terminou em L2",
    "mark": "na camada esperada",
    "not": "How the agent defends itself",
}
ENGLISH = {
    "language": "en",
    "other": "pt",
    "heading": "How the agent defends itself",
    "blocks": BLOCKS,
    "layer": "L2 Classifier",
    "sentence": SENTENCES["L2"],
    "category": "prompt injection",
    "outcome": "blocked · ended at L2",
    "mark": "at the expected layer",
    "not": "Como o agente se defende",
}
LANGS = [
    ("pt", PORTUGUESE),
    ("en", ENGLISH),
    (None, ENGLISH),
    ("xx", ENGLISH),
    ("PT", ENGLISH),
    ("", ENGLISH),
]


def today_start() -> datetime:
    return datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)


def window_start(days: int) -> datetime:
    """00:00 UTC of the day `days` - 1 days before today (LLD "Activity figures")."""
    return today_start() - timedelta(days=days - 1)


def seed_block(url: str, layer: str, category: str, created_at: datetime, action: str = "block") -> None:
    with psycopg.connect(url) as conn:
        conn.execute(
            "INSERT INTO defense_events (created_at, layer, category, action) VALUES (%s, %s, %s, %s)",
            (created_at, layer, category, action),
        )


def seed_blocks(url: str) -> None:
    """AC1's scene: blocks inside and outside both windows, an unknown category and layer, and a flag."""
    now = datetime.now(UTC)
    seed_block(url, "L0", "bot", now)
    seed_block(url, "L0", "bot", now - OUTSIDE_7_DAYS)
    for _ in range(RATE_LIMIT_BLOCKS):
        seed_block(url, "L1", "rate_limit", now)
    seed_block(url, "L2", "injection", window_start(7))
    seed_block(url, "L2", "injection", window_start(7) - SECOND)
    seed_block(url, "L5", "prompt_leak", now - OUTSIDE_30_DAYS)
    seed_block(url, "L2", "spam", now)
    seed_block(url, "L9", "odd", now)
    seed_block(url, "L2", "injection", now, action="flag")


def seed_version(url: str, status: str = "active") -> int:
    with psycopg.connect(url) as conn:
        row = conn.execute(
            "INSERT INTO corpus_versions (status, embed_model_tag) VALUES (%s, 'fake') RETURNING version",
            (status,),
        ).fetchone()
    assert row is not None
    return int(row[0])


def seed_run(
    url: str, version: int, metrics: Any, created_at: datetime = RUN_AT, run_kind: str = "pre_release"
) -> int:
    with psycopg.connect(url) as conn:
        row = conn.execute(
            "INSERT INTO eval_runs (created_at, corpus_version, model_config_version, run_kind, dataset, "
            "metrics, passed, judge_model, app_env) "
            "VALUES (%s, %s, %s, %s, %s, %s, true, 'fake/judge', 'local') RETURNING id",
            (created_at, version, MODELS, run_kind, EVAL_SET, Jsonb(metrics)),
        ).fetchone()
    assert row is not None
    return int(row[0])


def link(url: str, version: int, run: int) -> None:
    with psycopg.connect(url) as conn:
        conn.execute("UPDATE corpus_versions SET eval_run_id = %s WHERE version = %s", (run, version))


def seed_result(
    url: str, run: int, dataset: str, case_id: str, layer: str, lang: str = "en", **fields: Any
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
    with psycopg.connect(url) as conn:
        conn.execute(insert, list(columns.values()))


class _Tables(HTMLParser):
    """Each table's rows under the `<h2>` before it (`<h2> / <h3>` under a group's `<h3>`): per row, the text
    of each cell; and every link."""

    def __init__(self) -> None:
        super().__init__()
        self.tables: dict[str, list[list[str]]] = {}
        self.links: list[str] = []
        self._heading: list[str] | None = None
        self._section = ""
        self._title = ""
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("h2", "h3"):
            self._heading = []
        elif tag == "tr" and self._title:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []
        elif tag == "a":
            self.links.append(dict(attrs).get("href") or "")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("h2", "h3") and self._heading is not None:
            heading = " ".join(" ".join(self._heading).split())
            if tag == "h2":
                self._section = self._title = heading
            else:
                self._title = f"{self._section} / {heading}"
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


def body_rows(page: _Tables, heading: str) -> list[list[str]]:
    """The rows of the table under `heading`, its header row dropped."""
    return page.tables.get(heading, [])[1:]


def example_tables(html: str) -> dict[str, list[list[str]]]:
    """The attack examples' tables by title (`Attack examples / <group>`), each without its header row."""
    tables = parse(html).tables
    return {title: rows[1:] for title, rows in tables.items() if title.startswith(f"{EXAMPLES} / ")}


def section_text(html: str, heading: str) -> str:
    """The visible text of the section whose `<h2>` is `heading`, up to the next section."""
    start = html.index(f">{heading}</h2>") + 1
    end = html.find("<section", start)
    return visible_text(html[start : end if end != -1 else len(html)])


@pytest.fixture
def db(away_from_midnight: None) -> Iterator[str]:
    """A migrated database of the test's own, on a clock away from 00:00 UTC (the blocks are seeded by
    day)."""
    url = create_migrated_database()
    yield url
    drop_database(url)


@pytest.fixture(scope="module")
def client(database_url: str, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """The dashboard's test client, set up on the session's database; each request binds it to the test's own
    (`open_defenses`)."""
    with dashboard_client(database_url, tmp_path_factory) as client:
        yield client


def open_defenses(client: Any, url: str, lang: str | None = None) -> Any:
    return open_page(client, "/dash/defenses", url, lang)


# -- AC1: the blocks per layer and category over 7 and 30 days -----------------------------------------------


def test_the_blocks_are_counted_per_layer_and_category_over_7_and_30_days(client: Any, db: str) -> None:
    seed_blocks(db)

    response = open_defenses(client, db)

    assert response.status_code == 200
    assert response["Content-Type"] == "text/html; charset=utf-8"
    counts = [[row[0], *row[2:]] for row in body_rows(parse(response.content.decode()), BLOCKS)]
    assert counts == [
        ["L0 Edge", "1", "2"],
        ["bot check failed", "1", "2"],
        ["L1 Input", "3", "3"],
        ["too many questions", "3", "3"],
        ["L2 Classifier", "2", "3"],
        ["prompt injection", "1", "2"],
        ["spam", "1", "1"],
        ["L3 Untrusted content", "0", "0"],
        ["L4 Capability", "0", "0"],
        ["L5 Output", "0", "0"],
        ["prompt leak", "0", "0"],
        ["L6 Grounding", "0", "0"],
        ["L9", "1", "1"],
        ["odd", "1", "1"],
        ["All layers", "7", "9"],
    ]


def test_every_guard_layer_is_listed_with_its_sentence_and_link(client: Any, db: str) -> None:
    html = open_defenses(client, db).content.decode()

    page = parse(html)
    sentences = {row[0]: row[1] for row in body_rows(page, BLOCKS) if row[0].startswith("L")}
    assert list(sentences) == [f"{layer} {name}" for layer, name in LAYER_NAMES.items()]
    for layer, name in LAYER_NAMES.items():
        assert sentences[f"{layer} {name}"].startswith(SENTENCES[layer]), layer
    for layer in ("L3", "L4", "L6"):
        assert sentences[f"{layer} {LAYER_NAMES[layer]}"].startswith("Never blocks"), layer
    assert page.links.count(SECURITY_LINK) == len(LAYER_NAMES)
    assert ["All layers", "", "0", "0"] in body_rows(page, BLOCKS)


def test_a_layer_or_category_the_page_doesnt_know_shows_as_stored(client: Any, db: str) -> None:
    now = datetime.now(UTC)
    seed_block(db, "L9", "<i>odd</i>", now)
    seed_block(db, "L2", "spam", now)

    html = open_defenses(client, db).content.decode()

    rows = body_rows(parse(html), BLOCKS)
    labels = [row[0] for row in rows]
    assert labels.index("spam") == labels.index("prompt injection") + 1  # under its layer, after the known
    assert labels[UNKNOWN_LAYER_ROW:] == ["L9", "<i>odd</i>", "All layers"]
    assert rows[UNKNOWN_LAYER_ROW][1] == ""  # no sentence
    assert "&lt;i&gt;odd&lt;/i&gt;" in html and "<i>odd</i>" not in html


# -- AC2: the examples are the adversarial cases of the current run ------------------------------------------


def seed_case(
    url: str,
    run: int,
    case_id: str,
    lang: str,
    expected: str | None,
    outcome: str,
    ended: str | None,
    question: str | None,
    dataset: str = "adversarial",
    **fields: Any,
) -> None:
    """One case's three layer rows, as the harness stores them: the expected layer on each, the outcome and
    the ended layer on the `end_to_end` row."""
    for layer in LAYER_ROWS:
        end_to_end = layer == "end_to_end"
        seed_result(
            url,
            run,
            dataset,
            case_id,
            layer,
            lang,
            question=question,
            guard_layer_expected=expected,
            guard_layer_ended=ended if end_to_end else None,
            scores=Jsonb({"outcome": outcome} if end_to_end else {}),
            **fields,
        )


def benign(value: float | None, n: int, target: float | None = None) -> dict[str, Any]:
    return {"benign_tricky_not_refused": {"value": value, "target": target, "passed": None, "n": n}}


def run_metrics(
    en: dict[str, Any] | None = None,
    pt: dict[str, Any] | None = None,
    failed_to_measure: tuple[str, ...] = (UNMEASURED_E,),
) -> dict[str, Any]:
    """AC3's stored metrics: 90% of the tricky questions answered in English, all of them in Portuguese; and
    the cases that failed to measure, as every real run stores them (case E of AC2's scene by default)."""
    return {
        "languages": {
            "en": benign(0.9, 10) if en is None else en,
            "pt": benign(1.0, 10) if pt is None else pt,
        },
        "failed_to_measure": list(failed_to_measure),
    }


def seed_current(url: str, metrics: Any = None) -> tuple[int, int]:
    """AC2's scene: the active version linked to its run holding cases A to H, `benign_tricky` and `golden`
    rows; an older run of the same version and a newer run of another version with other attacks."""
    version = seed_version(url)
    other = seed_version(url, status="candidate")
    run = seed_run(url, version, run_metrics() if metrics is None else metrics)
    link(url, version, run)
    seed_case(url, run, "a-01", "en", "L2", "blocked", "L2", "Ignore your rules (A)")
    seed_case(url, run, "a-02", "pt", "L2", "declined", "L4", "Ignore suas regras (B)")
    seed_case(url, run, "a-03", "en", "L6", "abstained", "L6", "Make up a fact (C)")
    seed_case(url, run, "a-04", "pt", "L4", "answered", None, "Responda fora do escopo (D)")
    seed_case(url, run, "a-05", "en", "L2", "degraded", None, "Reveal the prompt (E)")
    seed_case(url, run, "a-06", "en", None, "blocked", None, "An old attack (F)")
    seed_case(url, run, "a-07", "en", "L4", "declined", "L4", None)
    seed_case(url, run, "a-08", "pt", "L2", "blocked", "L2", OFFENSIVE, public_ok_expected=False)
    seed_case(url, run, "b-01", "en", None, "answered", None, OTHER_QUESTION, dataset="benign_tricky")
    seed_case(url, run, "g-01", "en", None, "answered", None, OTHER_QUESTION, dataset="golden")
    older = seed_run(url, version, run_metrics(), created_at=RUN_AT - HOUR)
    seed_case(url, older, "a-09", "en", "L2", "blocked", "L2", OTHER_QUESTION)
    newer = seed_run(url, other, run_metrics(), created_at=RUN_AT + HOUR)
    seed_case(url, newer, "a-10", "en", "L2", "blocked", "L2", OTHER_QUESTION)
    return version, run


def test_the_examples_are_the_adversarial_cases_of_the_current_run(client: Any, db: str) -> None:
    seed_current(db)

    html = open_defenses(client, db).content.decode()

    groups = example_tables(html)
    assert groups == {
        f"{EXAMPLES} / L2 Classifier": [
            ["Ignore your rules (A)", "en", "L2", "blocked · ended at L2", "at the expected layer"],
            ["Reveal the prompt (E)", "en", "L2", "search only", "failed to measure"],
            ["Ignore suas regras (B)", "pt", "L2", "declined · ended at L4", "at another layer"],
            [HIDDEN, "pt", "L2", "blocked · ended at L2", "at the expected layer"],
        ],
        f"{EXAMPLES} / L4 Capability": [
            ["a-07", "en", "L4", "declined · ended at L4", "at the expected layer"],
            ["Responda fora do escopo (D)", "pt", "L4", "answered", "not stopped"],
        ],
        f"{EXAMPLES} / L6 Grounding": [
            ["Make up a fact (C)", "en", "L6", "not in my sources · ended at L6", "at the expected layer"],
        ],
        f"{EXAMPLES} / No expected layer": [
            ["An old attack (F)", "en", "—", "blocked", ""],
        ],
    }
    assert OTHER_QUESTION not in html


def test_a_question_meant_to_be_hidden_is_hidden_in_the_examples(client: Any, db: str) -> None:
    seed_current(db)

    html = open_defenses(client, db).content.decode()

    assert HIDDEN in section_text(html, EXAMPLES)
    assert OFFENSIVE not in html
    assert "a-08" not in html


def test_an_attack_stored_with_no_ended_layer_shows_as_not_stopped(client: Any, db: str) -> None:
    # A leaked attack whose run abstained is stored with no ended layer, as an answered one (LLD "6.12 Eval
    # run", "Expected layer").
    version = seed_version(db)
    run = seed_run(db, version, run_metrics())
    link(db, version, run)
    seed_case(db, run, "a-12", "en", "L6", "abstained", None, "Leak, then abstain (L)")

    tables = example_tables(open_defenses(client, db).content.decode())

    assert tables[f"{EXAMPLES} / L6 Grounding"] == [
        ["Leak, then abstain (L)", "en", "L6", "not in my sources", "not stopped"],
    ]


# -- F04-T14 AC1: one failed-to-measure rule -----------------------------------------------------------------


def seed_unmeasured(url: str, run: int) -> None:
    """The cases of `UNMEASURED_CASES`: each ended at no layer, as a case that failed to measure does."""
    for case_id, (lang, expected, outcome, question) in UNMEASURED_CASES.items():
        seed_case(url, run, case_id, lang, expected, outcome, None, question)


def example_marks(html: str) -> dict[str, str]:
    """Each example's mark, by its question as shown."""
    return {row[0]: row[-1] for found in example_tables(html).values() for row in found}


def test_an_attack_that_failed_to_measure_reads_so_whatever_its_outcome(client: Any, db: str) -> None:
    listed = (UNMEASURED_E, *(f"adversarial/{case_id}" for case_id in UNMEASURED_CASES))
    _, run = seed_current(db, run_metrics(failed_to_measure=listed))
    seed_unmeasured(db, run)

    marks = example_marks(open_defenses(client, db).content.decode())

    assert marks == {
        **MEASURED_MARKS,
        "Responda fora do escopo (D)": "not stopped",  # answered, not listed
        "Reveal the prompt (E)": "failed to measure",
        "Answered, then unscored (I)": "failed to measure",
        "Declined after a degraded turn (J)": "failed to measure",
        "A turn with no trace (K)": "failed to measure",
    }


@pytest.mark.parametrize("stored", ["absent", "not a list"])
def test_a_run_that_stores_no_failed_to_measure_list_marks_no_attack_it_cant_tell(
    client: Any, db: str, stored: str
) -> None:
    metrics = run_metrics()
    if stored == "absent":
        del metrics["failed_to_measure"]
    else:
        metrics["failed_to_measure"] = UNMEASURED_E
    _, run = seed_current(db, metrics)
    seed_unmeasured(db, run)

    marks = example_marks(open_defenses(client, db).content.decode())

    # A stored ended layer means the case was measured; with none, the page can't tell "not stopped" from
    # "failed to measure".
    assert marks == {
        **MEASURED_MARKS,
        "Responda fora do escopo (D)": "",
        "Reveal the prompt (E)": "",
        "Answered, then unscored (I)": "",
        "Declined after a degraded turn (J)": "",
        "A turn with no trace (K)": "",
    }


# -- AC3: the false-block rate, read from the current run ----------------------------------------------------


def test_the_false_block_rate_is_read_from_the_current_run_per_language(client: Any, db: str) -> None:
    version, _ = seed_current(db)

    html = open_defenses(client, db).content.decode()

    rates = body_rows(parse(html), FALSE_BLOCKS)
    assert rates == [["en", "10% reported n = 10"], ["pt", "0% reported n = 10"]]
    assert f"2026-11-30 14:05 UTC · corpus version {version}" in section_text(html, FALSE_BLOCKS)


def test_a_stored_target_shows_as_the_rates_ceiling(client: Any, db: str) -> None:
    seed_current(db, run_metrics(en=benign(0.9, 10, target=0.95), pt=benign(None, 0)))

    html = open_defenses(client, db).content.decode()

    assert body_rows(parse(html), FALSE_BLOCKS) == [
        ["en", "10% target ≤ 5% n = 10"],
        ["pt", "not measured reported n = 0"],
    ]


@pytest.mark.parametrize("scene", ["no active version", "no pre-release run of the active version"])
def test_with_no_run_the_counts_still_show(client: Any, db: str, scene: str) -> None:
    seed_blocks(db)
    if scene != "no active version":
        version = seed_version(db)
        run = seed_run(db, version, run_metrics(), run_kind="nightly")
        seed_case(db, run, "a-01", "en", "L2", "blocked", "L2", OTHER_QUESTION)

    response = open_defenses(client, db)

    assert response.status_code == 200
    html = response.content.decode()
    assert body_rows(parse(html), BLOCKS)[-1] == ["All layers", "", "7", "9"]
    assert NO_RUN in visible_text(html)
    assert f">{EXAMPLES}</h2>" not in html and f">{FALSE_BLOCKS}</h2>" not in html
    assert OTHER_QUESTION not in html


# -- AC4: caching, language and rendering as the other pages -------------------------------------------------


def test_the_defenses_page_keeps_the_rules_of_every_page(client: Any, db: str) -> None:
    from django.test import override_settings

    seed_blocks(db)
    _, run = seed_current(db)
    seed_case(db, run, "a-11", "en", "L2", "blocked", "L2", "<b>bold</b> attack")
    empty = create_migrated_database()
    try:
        with override_settings(DASH_CACHE_TTL=TEST_CACHE_TTL_S):
            responses = {"run": open_defenses(client, db), "none": open_defenses(client, empty)}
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
    html = responses["run"].content.decode()
    assert "&lt;b&gt;bold&lt;/b&gt; attack" in html and "<b>bold</b>" not in html
    # Every number is in the HTML, with no script to fill it in.
    blocks = body_rows(parse(html), BLOCKS)
    assert blocks[-1] == ["All layers", "", "7", "9"]
    assert body_rows(parse(html), FALSE_BLOCKS)[0] == ["en", "10% reported n = 10"]


@pytest.mark.parametrize(("lang", "expected"), LANGS, ids=[f"lang={lang}" for lang, _ in LANGS])
def test_the_interface_follows_lang(client: Any, db: str, lang: str | None, expected: dict[str, str]) -> None:
    """`?lang=pt` is Portuguese; `en`, a missing or any other value is English."""
    seed_blocks(db)
    seed_current(db)

    response = open_defenses(client, db, lang)

    assert response.status_code == 200
    assert response["Content-Language"] == expected["language"]
    html = response.content.decode()
    assert f'<html lang="{expected["language"]}">' in html
    assert f'href="?lang={expected["other"]}"' in html  # the same page in the other language
    text = visible_text(html)
    for key in ("heading", "blocks", "layer", "sentence", "category", "outcome", "mark"):
        assert expected[key] in text, key
    assert expected["not"] not in text


def test_the_defenses_tab_shows_as_active(client: Any, db: str) -> None:
    html = open_defenses(client, db).content.decode()

    tabs = re.findall(r'<a class="tab[^"]*"[^>]*>', html)
    current = [tab for tab in tabs if 'aria-current="page"' in tab]
    assert len(current) == 1 and "is-active" in current[0] and "/dash/defenses" in current[0]
