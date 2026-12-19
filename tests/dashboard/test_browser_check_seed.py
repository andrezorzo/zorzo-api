"""F05-T12: the browser check's seed (`tools/browser-check/seed.py`) and its `--evals` flag, which the
captures of the evals and defenses pages use (plan, "Figures: kinds, and how each is made", "Captures").

With the flag, the pages show every state their posts describe: a passed and a failed run, cases that failed
to measure, the live results of a nightly run, the blocks on L0, L1, L2 and L5, and each attack mark. Without
it, the seed writes neither, so the browser check's oracle (`check.mjs`) doesn't move.

The seed runs as the command it is, against a migrated database of each test's own; the pages are read through
the dashboard, in-process with Django's test client (DEBUG off).
"""

import importlib.util
import json
import re
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from types import ModuleType
from typing import Any

import psycopg
import pytest
from rag_core.adapters.eval_store import INSERT_RESULT, INSERT_RUN
from rag_core.evals.metrics import _capped, _gated, _reported

from tests.conftest import create_migrated_database, drop_database
from tests.dashboard.conftest import dashboard_client, open_page, parse_tables, visible_text

ROOT = Path(__file__).resolve().parents[2]
SEED = ROOT / "tools" / "browser-check" / "seed.py"
SEED_TIMEOUT_S = 120
PAID_MODELS = ROOT / "config" / "models.yaml"
BLOCKS = "Blocks per layer"
TREND = "Trend across versions"
EXAMPLES = "Attack examples"
MARKS = {"at the expected layer", "at another layer", "not stopped", "failed to measure"}
NO_RESULTS = "There are no results yet."
NO_RUN = "The attack examples and the measured false-block rate come with the first eval run."
LANGUAGES = ("en", "pt")
COLUMNS = re.compile(r"INSERT INTO \w+\s*\(([^)]*)\)")


def run_seed(url: str, out: Path, *flags: str) -> subprocess.CompletedProcess[str]:
    """The seed command on the database `url` (its name is a test's, so `--force-database-name`)."""
    return subprocess.run(
        [sys.executable, str(SEED), url, "--force-database-name", "--expected-out", str(out), *flags],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=SEED_TIMEOUT_S,
    )


def seeded(evals: bool, tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    url = create_migrated_database()
    out = tmp_path_factory.mktemp("seed") / "expected.json"
    done = run_seed(url, out, *(["--evals"] if evals else []))
    assert done.returncode == 0, done.stderr
    yield url
    drop_database(url)


# The seed places no block within a day of a window's edge, so a run that straddles midnight counts the same.
@pytest.fixture(scope="module")
def with_evals(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    yield from seeded(True, tmp_path_factory)


@pytest.fixture(scope="module")
def without_evals(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    yield from seeded(False, tmp_path_factory)


@pytest.fixture(scope="module")
def client(with_evals: str, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    with dashboard_client(with_evals, tmp_path_factory) as client:
        yield client


def block_counts(html: str) -> dict[str, list[str]]:
    """Each guard layer's row of the blocks table (its 7- and 30-day counts), by layer key."""
    rows = parse_tables(html).tables.get(BLOCKS, [])[1:]
    return {row[0].split()[0]: row[2:] for row in rows if row[0][:1] == "L"}


def example_marks(html: str) -> set[str]:
    """The marks the attack examples show."""
    tables = parse_tables(html).tables
    return {
        row[-1] for title, rows in tables.items() if title.startswith(f"{EXAMPLES} / ") for row in rows[1:]
    }


def test_the_evals_page_shows_a_passed_current_run_with_cases_that_failed_to_measure(
    client: Any, with_evals: str
) -> None:
    html = open_page(client, "/dash/evals", with_evals, "en").content.decode()

    text = visible_text(html)
    assert "Run passed · 2 cases failed to measure" in text
    assert "Live results" in parse_tables(html).tables  # the nightly run
    assert "Failures" in text


def test_the_trend_holds_a_blocked_run_and_the_live_one(client: Any, with_evals: str) -> None:
    html = open_page(client, "/dash/evals", with_evals, "en").content.decode()

    start = html.index(f">{TREND}</h2>")
    runs = visible_text(html[start : html.find("<section", start)])
    assert "· blocked" in runs
    assert "· live" in runs


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_metrics_show_in_both_languages(client: Any, with_evals: str, lang: str) -> None:
    html = open_page(client, "/dash/evals", with_evals, lang).content.decode()

    header = parse_tables(html).tables
    metric_tables = [rows for title, rows in header.items() if title.startswith(("Generation", "Geração"))]
    # The header: the metric, its sentence, then one column per language.
    assert metric_tables and metric_tables[0][0][-2:] == list(LANGUAGES)


def test_the_defenses_page_counts_blocks_on_the_blocking_layers(client: Any, with_evals: str) -> None:
    from pages.defense_catalog import CATEGORIES_BY_LAYER  # once Django is set up

    counts = block_counts(open_page(client, "/dash/defenses", with_evals, "en").content.decode())

    # the layers that write a block, by the defenses catalog, have some; the others none
    for layer, categories in CATEGORIES_BY_LAYER.items():
        if categories:
            week, month = (int(n) for n in counts[layer])
            assert 0 < week < month, layer
        else:
            assert counts[layer] == ["0", "0"], layer


def test_the_attack_examples_show_every_mark(client: Any, with_evals: str) -> None:
    html = open_page(client, "/dash/defenses", with_evals, "en").content.decode()

    assert example_marks(html) == MARKS


def test_without_the_flag_no_run_and_no_block_is_written(client: Any, without_evals: str) -> None:
    evals = open_page(client, "/dash/evals", without_evals, "en").content.decode()
    defenses = open_page(client, "/dash/defenses", without_evals, "en").content.decode()

    assert NO_RESULTS in visible_text(evals)
    assert NO_RUN in visible_text(defenses)
    assert all(counts == ["0", "0"] for counts in block_counts(defenses).values())


def test_a_database_with_eval_rows_is_refused(tmp_path: Path) -> None:
    """A fresh, migrated database whose only row is in one of the flag's tables: the flag's guard refuses."""
    url = create_migrated_database()
    try:
        with psycopg.connect(url) as conn:
            conn.execute(
                "INSERT INTO defense_events (layer, category, action) VALUES ('L1', 'rate_limit', 'block')"
            )
        done = run_seed(url, tmp_path / "expected.json", "--evals")
    finally:
        drop_database(url)

    assert done.returncode == 1
    assert "refusing: defense_events already has rows" in done.stderr


def _seed_evals() -> ModuleType:
    """`tools/browser-check/seed_evals.py`, imported by its path (the folder is no package)."""
    spec = importlib.util.spec_from_file_location("seed_evals", SEED.parent / "seed_evals.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _columns(statement: str) -> list[str]:
    found = COLUMNS.search(statement)
    assert found is not None, statement
    return [name.strip() for name in found[1].split(",")]


@pytest.mark.parametrize(
    ("value", "target", "at_most", "expected"),
    [
        pytest.param(0.95, 0.9, False, _gated(0.95, 0.9, 3), id="passing"),
        pytest.param(0.85, 0.9, False, _gated(0.85, 0.9, 3), id="failing"),
        pytest.param(0, 0, True, _capped(0, 0, 3), id="passing ceiling"),
        pytest.param(2, 0, True, _capped(2, 0, 3), id="failing ceiling"),
        pytest.param(0.75, None, False, _reported(0.75, 3), id="no target"),
    ],
)
def test_the_seeds_metric_has_the_harness_shape(
    value: float, target: float | None, at_most: bool, expected: dict[str, Any]
) -> None:
    assert _seed_evals().metric(value, target, 3, at_most) == expected


def test_the_seed_writes_the_columns_the_eval_store_writes() -> None:
    """The seed sets the run's `created_at`, which the store leaves to the database, and stores no answer."""
    seed = _seed_evals()
    assert _columns(seed.RUN_INSERT) == ["created_at", *_columns(INSERT_RUN.text)]
    assert _columns(seed.RESULT_INSERT) == [name for name in _columns(INSERT_RESULT.text) if name != "answer"]


def seed_oracle(tmp_path: Path, *models: Path) -> tuple[str, list[dict[str, Any]]]:
    """A fresh seeded database (with `models` as the seed's models file, when given) and the oracle's
    spending days."""
    url = create_migrated_database()
    out = tmp_path / "expected.json"
    done = subprocess.run(
        [
            sys.executable,
            str(SEED),
            url,
            *map(str, models),
            "--force-database-name",
            "--expected-out",
            str(out),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=SEED_TIMEOUT_S,
    )
    assert done.returncode == 0, done.stderr
    return url, json.loads(out.read_text())["spend_days"]


def test_the_oracles_estimated_spending_is_the_pages_at_the_paid_prices(
    tmp_path: Path, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """F02-T51: with a models file of paid prices the oracle's `estimated` is each day's figure of the
    daily spending's table."""
    from django.test import override_settings

    models = ROOT / "config/models.yaml"
    url, days = seed_oracle(tmp_path, models)
    try:
        with dashboard_client(url, tmp_path_factory) as client, override_settings(MODELS_FILE=models):
            html = open_page(client, "/dash/", url, "en").content.decode()
    finally:
        drop_database(url)
    rows = parse_tables(html).figures["Daily spending"][1:]
    assert [row[2] for row in rows] == [cost(day["estimated"]) for day in days]
    assert any(Decimal(day["estimated"]) > 0 for day in days)


def cost(value: str) -> str:
    return "US$ 0" if Decimal(value) == 0 else f"US$ {Decimal(value).normalize():f}"


def test_the_oracles_estimate_is_null_without_a_paid_price_for_every_stage(tmp_path: Path) -> None:
    url, days = seed_oracle(tmp_path)  # the default file, config/models.local.yaml
    drop_database(url)
    assert [day["estimated"] for day in days] == [None] * len(days)


UNREACHABLE_URL = "postgresql://nobody:nothing@127.0.0.1:1/zorzo_unreachable"  # nothing listens on port 1


@contextmanager
def seeded_with_flags(
    tmp_path: Path, *flags: str
) -> Iterator[tuple[subprocess.CompletedProcess[str], Path, dict[str, Decimal]]]:
    """A fresh migrated database seeded with `flags` (config/models.yaml as the models file, whatever the
    seed's exit code): the run, its oracle file and the `budget_daily` rows read back; dropped on exit."""
    url = create_migrated_database()
    out = tmp_path / "expected.json"
    try:
        done = run_seed(url, out, str(PAID_MODELS), *flags)
        yield done, out, budget_rows(url)
    finally:
        drop_database(url)


def budget_rows(url: str) -> dict[str, Decimal]:
    with psycopg.connect(url) as conn:
        return {str(day): cost for day, cost in conn.execute("SELECT day, cost_usd FROM budget_daily")}


def test_with_a_paid_share_each_days_spending_is_that_share_of_its_estimate(tmp_path: Path) -> None:
    """F02-T53 D3: each row is 0.25 of the oracle's estimate, rounded half up to six decimals; the empty day
    has no row and the oracle's spend is the rows."""
    with seeded_with_flags(tmp_path, "--paid-share", "0.25") as (done, out, rows):
        assert done.returncode == 0, done.stderr
    days = json.loads(out.read_text())["spend_days"]
    no_row = {d["date"] for d in days} - rows.keys()
    assert len(no_row) == 1  # the day with no row
    expected_spending = {
        d["date"]: Decimal(0)
        if d["date"] in no_row
        else (Decimal(d["estimated"]) * Decimal("0.25")).quantize(Decimal("0.000001"), ROUND_HALF_UP)
        for d in days
    }
    assert {d["date"]: rows.get(d["date"], Decimal(0)) for d in days} == expected_spending
    assert all(
        Decimal(d["cost"]) == expected_spending[d["date"]] for d in days
    )  # the oracle's spend is the rows
    assert any(cost > 0 for cost in rows.values())


def test_a_paid_share_needs_a_paid_price_for_every_stage(tmp_path: Path) -> None:
    # The refusal comes before the connection, so a database nobody can reach shows nothing was written.
    done = run_seed(
        UNREACHABLE_URL,
        tmp_path / "expected.json",
        str(ROOT / "config/models.local.yaml"),
        "--paid-share",
        "0.25",
    )
    assert done.returncode == 2
    assert "paid price" in done.stderr


@pytest.mark.parametrize("share", ["-0.1", "1.5", "abc", "NaN", "Infinity"])
def test_a_paid_share_outside_0_to_1_is_refused(tmp_path: Path, share: str) -> None:
    # Same: argparse refuses the value before the seed connects, so the unreachable database stays untouched.
    done = run_seed(UNREACHABLE_URL, tmp_path / "expected.json", str(PAID_MODELS), "--paid-share", share)
    assert done.returncode == 2
    assert "is not a number from 0 to 1" in done.stderr


def test_a_paid_share_of_zero_writes_zero_rows_and_without_it_nothing_changes(
    tmp_path: Path, without_evals: str
) -> None:
    with seeded_with_flags(tmp_path, "--paid-share", "0") as (done, _, zero):
        assert done.returncode == 0, done.stderr
    assert zero and set(zero.values()) == {Decimal(0)}
    plain = budget_rows(without_evals)  # the plain seed of the module's fixture
    assert any(cost >= Decimal("0.01") for cost in plain.values())  # the random draws of US$ 0.01 to 0.07
