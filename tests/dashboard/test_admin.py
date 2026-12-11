"""F02-T10: the owner's admin under `/dash/admin/` (spec, seam 2) and its "remove from public view" action.

The staff account is made by the real `createsuperuser` command; AC1's first test logs in through the admin's
login form with CSRF checks on, as a browser does, and the others start from a session (`force_login`), CSRF
checks still on. Traces are seeded by SQL, as the API writes them. The public
pages and the admin run in-process with Django's test client against the fixture corpus database; the admin
on the URLconf the settings pick for the admin process (`DASH_ADMIN=on`).
"""

import functools
import json
import os
import re
import secrets
import subprocess
import sys
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg
import pytest
from psycopg.rows import dict_row

from tests.conftest import ROOT, reset_tables
from tests.dashboard.conftest import insert_public_trace, run_dashboard, visible_text

ADMIN = "/dash/admin/"
TRACES = f"{ADMIN}data/publictrace/"
LOGIN_FORM = 'name="password"'
OWNER = "owner"
PASSWORD_BYTES = 24  # a fresh random password per test run, never written to a file
FIRST_REMOVAL_AGO = timedelta(days=1)  # a removal earlier than the one the test makes
JUST_BEFORE = timedelta(minutes=1)
ACTION = "remove_from_public_view"
LOGIN_TABLES = ("django_session", "django_admin_log")
WRITE_CONTROLS = (
    'name="_save"',
    'name="_continue"',
    'name="_addanother"',
    'name="_saveasnew"',
    'class="addlink"',
    'class="deletelink"',
)
ADMIN_MIDDLEWARE = (
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
)
# F02-T36: the admin's own cookie names (LLD "3. Security", admin), written out so a settings change that
# drops them fails; Django's defaults, which any other Django app on 127.0.0.1 shares, are never read or set.
ADMIN_SESSION_COOKIE = "zorzo_admin_session"
ADMIN_CSRF_COOKIE = "zorzo_admin_csrf"
DEFAULT_COOKIES = ("sessionid", "csrftoken")
# F02-T36 AC2: each process's middleware, in order; in the admin's, Session runs before Common, as Django
# documents, so CommonMiddleware's APPEND_SLASH redirect keeps the session's `Set-Cookie` and `Vary: Cookie`.
ADMIN_PROCESS_MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "csp.middleware.CSPMiddleware",
]
PUBLIC_PROCESS_MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "csp.middleware.CSPMiddleware",
]
SHORT_SESSION_KEY = "x"  # under Django's 8 characters: the session middleware deletes the cookie
# Django's `never_cache` on every admin view (contract, response headers).
NEVER_CACHE = {"max-age=0", "no-cache", "no-store", "must-revalidate", "private"}
# One row in each `data` table the fixture corpus leaves empty; the corpus fills `corpus_versions`,
# `documents` and `chunks`. `%(trace)s` is a seeded trace's id, `%(dim)s` the embeddings' dimension.
SEED_ROWS = {
    "answer_cache": (
        "INSERT INTO answer_cache (question_scrubbed, lang, corpus_version, model_config_version, answer, "
        "trace_id, expires_at, embedding) SELECT 'Cached question?', 'en', max(version), 'v1', '{}', "
        "%(trace)s, now() + interval '1 day', array_fill(0.1::real, ARRAY[%(dim)s])::vector "
        "FROM corpus_versions"
    ),
    "trace_spans": (
        "INSERT INTO trace_spans (trace_id, step, started_at, latency_ms) "
        "VALUES (%(trace)s, 'route', now(), 10)"
    ),
    "trace_removals": "INSERT INTO trace_removals (trace_id) VALUES (%(trace)s)",
    "questions_log": (
        "INSERT INTO questions_log (trace_id, question_scrubbed, outcome) "
        "VALUES (%(trace)s, 'Logged question?', 'answered')"
    ),
    "defense_events": (
        "INSERT INTO defense_events (layer, category, action) VALUES ('L1', 'rate_limit', 'block')"
    ),
    "log_events": (
        "INSERT INTO log_events (level, source, component, event) VALUES ('info', 'app', 'api', 'started')"
    ),
    "rate_buckets": "INSERT INTO rate_buckets (key, tokens, refilled_at) VALUES ('test-bucket', 1, now())",
    "budget_daily": "INSERT INTO budget_daily (day) VALUES ((now() AT TIME ZONE 'UTC')::date)",
    "eval_runs": (
        "INSERT INTO eval_runs (corpus_version, model_config_version, run_kind, dataset, metrics, passed, "
        "judge_model, app_env) VALUES (1, 'v1', 'nightly', 'zorzo@abc', '{}', true, 'p/m', 'local')"
    ),
    "eval_results": (
        "INSERT INTO eval_results (eval_run_id, dataset, question_id, lang, layer, passed) "
        "SELECT max(id), 'golden', 'g1', 'en', 'retrieval', true FROM eval_runs"
    ),
    "external_snapshots": (
        "INSERT INTO external_snapshots (source, kind, payload) VALUES ('uptimerobot', 'uptime', '{}')"
    ),
    "alert_states": "INSERT INTO alert_states (kind) VALUES ('budget_exhausted')",
    "gateway_states": (
        "INSERT INTO gateway_states (process_id, seq, taken_at, fresh_until, mode, models_sha256) "
        "VALUES (gen_random_uuid(), 1, now(), now() + interval '1 minute', 'normal', 'seeded')"
    ),
}


@functools.cache
def process_settings(dash_admin: str | None) -> dict[str, Any]:
    """The URLconf and middleware the dashboard's settings pick with `DASH_ADMIN` set to `dash_admin` (None:
    unset), read in a fresh process since Django reads its settings once; once per value."""
    env = {k: v for k, v in os.environ.items() if k != "DASH_ADMIN"}
    if dash_admin is not None:
        env["DASH_ADMIN"] = dash_admin
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import json; from django.conf import settings; "
            "print(json.dumps({'ROOT_URLCONF': settings.ROOT_URLCONF, 'MIDDLEWARE': settings.MIDDLEWARE}))",
        ],
        cwd=ROOT / "apps/dashboard",
        env={
            **env,
            "DJANGO_SETTINGS_MODULE": "rag_dashboard.settings",
            "DATABASE_URL": "postgresql://unused/unused",
            "APP_ENV": "local",
        },
        capture_output=True,
        text=True,
        check=True,
    )
    return dict(json.loads(result.stdout))


@contextmanager
def admin_process() -> Iterator[None]:
    """The in-process dashboard with the admin process's URLconf and middleware (`DASH_ADMIN=on`)."""
    from django.test import override_settings

    with override_settings(**process_settings("on")):
        yield


@dataclass(frozen=True)
class Account:
    username: str
    password: str


@pytest.fixture(scope="module")
def account(pages: Any, corpus_database: str) -> Iterator[Account]:
    """The owner's staff account, made by the real `createsuperuser --noinput`, its password only in the
    command's environment (LLD "3. Security", admin)."""
    owner = Account(OWNER, secrets.token_urlsafe(PASSWORD_BYTES))
    result = run_dashboard(
        [
            str(ROOT / "apps/dashboard/manage.py"),
            "createsuperuser",
            "--noinput",
            "--username",
            owner.username,
            "--email",
            "owner@example.invalid",
        ],
        corpus_database,
        env={"DJANGO_SUPERUSER_PASSWORD": owner.password},
    )
    assert result.returncode == 0, result.stderr
    yield owner
    reset_tables(corpus_database, *LOGIN_TABLES, "auth_user")


@pytest.fixture
def db(corpus_database: str) -> Iterator[str]:
    """The fixture corpus database with no traces (nor their removals) before and after the test."""
    reset_tables(corpus_database, "public_traces")
    yield corpus_database
    reset_tables(corpus_database, "public_traces")


@pytest.fixture
def admin_urls() -> Iterator[None]:
    """The admin process's URLconf and middleware, as the settings pick them with `DASH_ADMIN=on`."""
    with admin_process():
        yield


def csrf_token(client: Any) -> str:
    return str(client.cookies[ADMIN_CSRF_COOKIE].value)


def log_in(account: Account) -> Any:
    """A client logged in through the admin's login form, with CSRF checks on as in a browser."""
    from django.test import Client

    client = Client(enforce_csrf_checks=True)
    form = client.get(f"{ADMIN}login/")
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', form.content.decode())
    assert token is not None
    response = client.post(
        f"{ADMIN}login/",
        {
            "username": account.username,
            "password": account.password,
            "next": ADMIN,
            "csrfmiddlewaretoken": token.group(1),
        },
    )
    assert response.status_code == 302 and response["Location"] == ADMIN
    return client


def logged_in(account: Account) -> Any:
    """A client with the owner's session, CSRF checks on, and the CSRF cookie the admin's pages set. The login
    form itself is exercised by AC1's first test."""
    from django.contrib.auth import get_user_model
    from django.test import Client

    client = Client(enforce_csrf_checks=True)
    client.force_login(get_user_model().objects.get(username=account.username))
    assert client.get(ADMIN).status_code == 200  # renders the logout form's token, setting the cookie
    return client


@pytest.fixture
def owner(account: Account, admin_urls: None) -> Any:
    return logged_in(account)


def seed_trace(
    url: str,
    question: str,
    *,
    outcome: str = "answered",
    public_ok: bool = True,
    removed_at: datetime | None = None,
    created_at: datetime | None = None,
) -> uuid.UUID:
    with psycopg.connect(url) as conn:
        return insert_public_trace(
            conn,
            created_at=created_at,
            outcome=outcome,
            public_ok=public_ok,
            removed_at=removed_at,
            question=question,
        )


def run_action(
    client: Any,
    *trace_ids: object,
    action: str = ACTION,
    url: str = TRACES,
    token: bool = True,
    follow: bool = True,
) -> Any:
    """Posts the action form of a changelist; `token=False` leaves out the CSRF token."""
    form = {"action": action, "_selected_action": [str(t) for t in trace_ids], "index": "0"}
    if token:
        form["csrfmiddlewaretoken"] = csrf_token(client)
    return client.post(url, form, follow=follow)


def trace_row(url: str, trace_id: object) -> dict[str, Any]:
    with psycopg.connect(url, row_factory=dict_row) as conn:
        row = conn.execute("SELECT * FROM public_traces WHERE id = %s", (trace_id,)).fetchone()
    assert row is not None
    return row


def removals(url: str, trace_id: object) -> list[dict[str, Any]]:
    with psycopg.connect(url, row_factory=dict_row) as conn:
        return conn.execute("SELECT * FROM trace_removals WHERE trace_id = %s", (trace_id,)).fetchall()


# -- AC1: the removal action sets removed_at and records who, when and which trace --------------------------


def test_the_removal_action_sets_removed_at_and_records_who_when_and_which_trace(
    admin_urls: None, db: str, account: Account
) -> None:
    trace_id = seed_trace(db, "Which AWS services has he used?")

    response = run_action(log_in(account), trace_id)  # logged in through the admin's form

    assert response.redirect_chain == [(TRACES, 302)]
    trace = trace_row(db, trace_id)
    assert trace["removed_at"] is not None
    [removal] = removals(db, trace_id)
    assert removal["removed_by"] == account.username
    assert removal["removed_at"] is not None
    assert removal["reason"] is None


def test_the_removal_and_the_trace_share_one_time(owner: Any, db: str) -> None:
    trace_id = seed_trace(db, "Which AWS services has he used?")

    run_action(owner, trace_id)

    [removal] = removals(db, trace_id)
    assert removal["removed_at"] == trace_row(db, trace_id)["removed_at"]  # one transaction's now()


def test_a_trace_already_removed_keeps_its_first_removal(owner: Any, db: str) -> None:
    first_removal = datetime.now(UTC) - FIRST_REMOVAL_AGO
    fresh = seed_trace(db, "Fresh question?")
    removed = seed_trace(db, "Removed question?", removed_at=first_removal)

    response = run_action(owner, fresh, removed)

    assert trace_row(db, removed)["removed_at"] == first_removal
    assert removals(db, removed) == []
    assert len(removals(db, fresh)) == 1
    assert "Removed from public view: 1. Already removed: 1." in visible_text(response.content.decode())


# -- AC2: a removed trace answers 410 and leaves the recent questions ---------------------------------------


def test_a_removed_trace_answers_410_and_leaves_the_recent_questions(
    pages: Any, db: str, account: Account
) -> None:
    question = "Which databases has he designed?"
    trace_id = seed_trace(db, question, created_at=datetime.now(UTC) - JUST_BEFORE)
    assert pages.get(f"/dash/t/{trace_id}").status_code == 200
    assert question in visible_text(pages.get("/dash/").content.decode())

    with admin_process():
        run_action(logged_in(account), trace_id)

    response = pages.get(f"/dash/t/{trace_id}")
    assert response.status_code == 410
    assert "This trace was removed" in visible_text(response.content.decode())
    assert question not in pages.get("/dash/").content.decode()


# -- AC3: no other admin write is allowed; the hidden questions are listed for review ----------------------


@dataclass(frozen=True)
class Table:
    name: str  # the database table
    model: str  # the admin's model name, as in its URLs
    pk: str  # one row's primary key, quoted for an admin URL


@pytest.fixture
def every_table(db: str) -> Iterator[list[Table]]:
    """One row in every table of the `data` app; the seeded rows are deleted after the test. Per test, not
    per module: the session's autouse fixture empties `answer_cache` before each test."""
    from data.models import EMBEDDING_DIM
    from django.apps import apps
    from django.contrib.admin.utils import quote

    reset_tables(db, *SEED_ROWS)  # rows another test left (e.g. an alert state) would collide with the seeds
    trace_id = seed_trace(db, "Seeded question?")
    with psycopg.connect(db) as conn:
        for sql in SEED_ROWS.values():
            conn.execute(sql, {"trace": trace_id, "dim": EMBEDDING_DIM})
    tables = []
    with psycopg.connect(db) as conn:
        for model in apps.get_app_config("data").get_models():
            meta = model._meta
            row = conn.execute(f"SELECT {meta.pk.column} FROM {meta.db_table} LIMIT 1").fetchone()
            assert row is not None, meta.db_table  # a new table needs a row in SEED_ROWS
            tables.append(Table(meta.db_table, str(meta.model_name), quote(str(row[0]))))
    yield tables
    reset_tables(db, *SEED_ROWS)


def snapshot(url: str, tables: list[Table]) -> dict[str, tuple[Any, ...] | None]:
    """Each table's row count and a digest of its rows' content."""
    with psycopg.connect(url) as conn:
        return {
            t.name: conn.execute(
                "SELECT count(*), md5(coalesce(string_agg(r::text, '|' ORDER BY r::text), '')) "
                f"FROM {t.name} r"
            ).fetchone()
            for t in tables
        }


def action_choices(html: str) -> list[str]:
    select = re.search(r'<select name="action".*?</select>', html, re.S)
    return [] if select is None else [v for v in re.findall(r'value="([^"]*)"', select.group(0)) if v]


def test_every_table_is_listed_read_only(owner: Any, db: str, every_table: list[Table]) -> None:
    index = owner.get(ADMIN)
    assert index.status_code == 200
    assert not any(control in index.content.decode() for control in WRITE_CONTROLS)
    assert "password_change" not in index.content.decode()  # no "change password" link in the header

    for table in every_table:
        listing = owner.get(f"{ADMIN}data/{table.model}/")
        row = owner.get(f"{ADMIN}data/{table.model}/{table.pk}/change/")
        for response in (listing, row):
            assert response.status_code == 200, table.name
            html = response.content.decode()
            for control in WRITE_CONTROLS:
                assert control not in html, (table.name, control)
        expected = [ACTION] if table.name == "public_traces" else []
        assert action_choices(listing.content.decode()) == expected, table.name

    traces = owner.get(TRACES)
    assert set(traces["Cache-Control"].replace(" ", "").split(",")) == NEVER_CACHE


def test_no_other_admin_write_is_allowed(owner: Any, db: str, every_table: list[Table]) -> None:
    before = snapshot(db, every_table)
    token = {"csrfmiddlewaretoken": csrf_token(owner)}

    for table in every_table:
        base = f"{ADMIN}data/{table.model}/"
        refused = {
            "add page": owner.get(f"{base}add/"),
            "add post": owner.post(f"{base}add/", token),
            "change post": owner.post(f"{base}{table.pk}/change/", token),
            "delete page": owner.get(f"{base}{table.pk}/delete/"),
            "delete post": owner.post(f"{base}{table.pk}/delete/", {**token, "post": "yes"}),
        }
        for what, response in refused.items():
            assert response.status_code == 403, (table.name, what)
        deleted = owner.post(
            base,
            {**token, "action": "delete_selected", "_selected_action": table.pk, "index": "0", "post": "yes"},
        )
        assert deleted.status_code in (200, 302), table.name  # ignored, as an action the list doesn't have
        assert "Are you sure?" not in deleted.content.decode(), table.name

    for path in ("password_change/", "password_change/done/"):
        assert owner.get(f"{ADMIN}{path}").status_code == 403, path
        assert owner.post(f"{ADMIN}{path}", token).status_code == 403, path
    for path in ("auth/user/", "auth/user/add/", "auth/group/", "auth/group/add/"):
        assert owner.get(f"{ADMIN}{path}").status_code == 404, path

    assert snapshot(db, every_table) == before


def test_only_the_admin_process_has_the_admin_middleware(owner: Any) -> None:
    for middleware in ADMIN_MIDDLEWARE:  # each can set a cookie on a public page
        assert middleware in process_settings("on")["MIDDLEWARE"], middleware
        assert middleware not in process_settings(None)["MIDDLEWARE"], middleware

    response = run_action(owner, uuid.uuid4(), token=False, follow=False)

    assert response.status_code == 403  # no CSRF token


def test_the_admin_needs_a_login(admin_urls: None, account: Account, db: str) -> None:
    from django.test import Client

    trace_id = seed_trace(db, "Unremoved question?")
    visitor = Client(enforce_csrf_checks=True)
    visitor.get(f"{ADMIN}login/")  # a valid CSRF cookie, so only the missing login refuses the post

    response = run_action(visitor, trace_id, follow=False)

    assert response.status_code == 302
    assert response["Location"].startswith(f"{ADMIN}login/?next=")
    assert trace_row(db, trace_id)["removed_at"] is None
    assert removals(db, trace_id) == []


def test_the_hidden_questions_are_listed_for_review(owner: Any, db: str) -> None:
    hidden = ["Hidden question one?", "Hidden <b>question</b> two?"]
    public = ["Public question one?", "Public question two?"]
    for question in hidden:
        seed_trace(db, question, public_ok=False)
    for question in public:
        seed_trace(db, question)

    response = owner.get(TRACES, {"public_ok__exact": "0"})

    assert response.status_code == 200
    html = response.content.decode()
    text = visible_text(html)
    for question in hidden:
        assert question in text
    assert "<b>question</b>" not in html  # escaped, like the public pages
    for question in public:
        assert question not in text


def test_the_traces_list_shows_the_question_without_loading_the_payload(owner: Any, db: str) -> None:
    """F02-T23: the list reads only the payload's question, and a payload that isn't an object lists with an
    empty question cell instead of answering 500."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    question = "Which payload does the list read?"
    seed_trace(db, question)
    not_an_object = seed_trace(db, "Overwritten below")
    with psycopg.connect(db) as conn:
        conn.execute("UPDATE public_traces SET payload = '[1, 2]' WHERE id = %s", (not_an_object,))

    with CaptureQueriesContext(connection) as queries:
        response = owner.get(TRACES)

    assert response.status_code == 200
    html = response.content.decode()
    assert question in visible_text(html)
    # The array's row: the admin's empty marker as the link text.
    link = f'<a href="{TRACES}{not_an_object}/change/">-</a>'
    assert f'<th class="field-question">{link}</th>' in html
    [listing] = [q["sql"] for q in queries.captured_queries if "->> 'question'" in q["sql"]]
    assert '"payload"' not in listing.replace('"public_traces"."payload" ->> \'question\'', "")


# -- F02-T36 AC1: the admin's cookies have their own names --------------------------------------------------


def test_the_admins_session_and_csrf_cookies_have_their_own_names(admin_urls: None, account: Account) -> None:
    from django.test import Client

    client = Client(enforce_csrf_checks=True)
    form = client.get(f"{ADMIN}login/")
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', form.content.decode())
    assert token is not None
    login = client.post(
        f"{ADMIN}login/",
        {
            "username": account.username,
            "password": account.password,
            "next": ADMIN,
            "csrfmiddlewaretoken": token.group(1),
        },
    )
    assert login.status_code == 302 and login["Location"] == ADMIN
    index = client.get(ADMIN)
    assert index.status_code == 200

    set_names = {name for response in (form, login, index) for name in response.cookies}
    assert set_names == {ADMIN_SESSION_COOKIE, ADMIN_CSRF_COOKIE}
    assert not set_names & set(DEFAULT_COOKIES)


def test_the_admin_ignores_a_session_under_djangos_default_name(admin_urls: None, account: Account) -> None:
    from django.test import Client

    session_key = logged_in(account).cookies[ADMIN_SESSION_COOKIE].value
    under_its_name = Client()
    under_its_name.cookies[ADMIN_SESSION_COOKIE] = session_key
    assert under_its_name.get(ADMIN).status_code == 200  # the session is live

    default_named = Client()
    default_named.cookies["sessionid"] = session_key
    response = default_named.get(ADMIN)

    assert response.status_code == 302
    assert response["Location"].startswith(f"{ADMIN}login/?next=")


# -- F02-T36 AC5: the admin's messages live in the session -------------------------------------------------


def test_the_removals_confirmation_travels_in_the_session_not_in_a_cookie(owner: Any, db: str) -> None:
    trace_id = seed_trace(db, "Which AWS services has he used?")

    assert "messages" not in owner.cookies

    response = run_action(owner, trace_id, follow=True)

    assert response.redirect_chain == [(TRACES, 302)]
    # The client's jar takes every `Set-Cookie` of the chain, the action's redirect included, even a deletion.
    assert "messages" not in owner.cookies
    assert "Removed from public view: 1. Already removed: 0." in visible_text(response.content.decode())


# -- F02-T36 AC2: the session middleware runs before CommonMiddleware ---------------------------------------


def test_the_session_middleware_runs_before_common_middleware() -> None:
    assert process_settings("on")["MIDDLEWARE"] == ADMIN_PROCESS_MIDDLEWARE
    assert process_settings(None)["MIDDLEWARE"] == PUBLIC_PROCESS_MIDDLEWARE


def test_the_append_slash_redirect_of_dash_admin_keeps_the_sessions_cookie(
    pages: Any, admin_urls: None
) -> None:
    from django.test import Client

    client = Client()
    client.cookies[ADMIN_SESSION_COOKIE] = SHORT_SESSION_KEY

    response = client.get(ADMIN.rstrip("/"))

    assert response.status_code == 301
    assert response["Location"] == ADMIN
    deleted = response.cookies[ADMIN_SESSION_COOKIE]
    assert deleted.value == ""
    assert deleted["max-age"] == 0
    assert "Cookie" in {v.strip() for v in response.get("Vary", "").split(",")}


# -- AC5: the public dashboard has no admin -----------------------------------------------------------------


def test_the_public_dashboard_has_no_admin(pages: Any) -> None:
    from django.test import Client, override_settings

    public = process_settings(None)
    assert process_settings("off") == public  # anything but `on` is the public process

    with override_settings(**public):
        for path in (ADMIN, f"{ADMIN}login/", f"{ADMIN}data/publictrace/"):
            response = pages.get(path)
            assert response.status_code == 404, path
            assert LOGIN_FORM not in response.content.decode(), path

    with admin_process():
        response = Client().get(f"{ADMIN}login/")
    assert response.status_code == 200
    assert LOGIN_FORM in response.content.decode()
    assert "Username: Password:" in visible_text(response.content.decode())
