# AGENTS.md — apps/dashboard

Django: the public `/dash` pages (the `pages` app, from F02) and the `data` app, which owns the schema of the
whole system (LLD "Data"). It never imports `core` (ADR 0015).

## Commands

Run from the repository root, with Postgres up.

| What | Command |
| --- | --- |
| Apply migrations | `APP_ENV=local DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo uv run python apps/dashboard/manage.py migrate` |
| Create a migration | `APP_ENV=local DATABASE_URL=… uv run python apps/dashboard/manage.py makemigrations data -n <what_changes>` |
| Run the retention job (LLD "6.11 Retention"; nightly on the VPS through `infra/systemd/`) | `APP_ENV=local DATABASE_URL=… uv run python apps/dashboard/manage.py retention` |
| Serve the pages (http://127.0.0.1:8001/dash/t/<id>; in compose, the `dashboard` service) | `APP_ENV=local DATABASE_URL=… uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8001 rag_dashboard.wsgi:application` |
| Compile the translations after editing `pages/locale/pt/LC_MESSAGES/django.po` (commit the `.po` and the `.mo`; the image has no `gettext`) | `cd apps/dashboard/pages && APP_ENV=local DATABASE_URL=… uv run python ../manage.py compilemessages` (needs GNU gettext); without it, `uvx --from babel==2.17.0 pybabel compile -i locale/pt/LC_MESSAGES/django.po -o locale/pt/LC_MESSAGES/django.mo` |
| Page tests (Django's test client, in-process, against the database the real API or ingest writes) | `uv run pytest tests/dashboard/test_trace_page.py tests/dashboard/test_sources_page.py -q` |
| Pull the external snapshots (LLD "7. Background processes"; every `SNAPSHOT_INTERVAL` on the VPS through `infra/systemd/`; skipped without `UPTIMEROBOT_API_KEY`) | `APP_ENV=local DATABASE_URL=… uv run python apps/dashboard/manage.py pull_snapshots` |
| Retention, snapshot pull and unit tests | `uv run pytest tests/dashboard tests/infra -q` |
| Schema tests | `uv run pytest tests/schema -q` |

## Practices

- Pages render inside `translation.override(page_language(request))`: the language comes only from `?lang=`
  (LLD "Dashboard pages"); stored text is always escaped by the templates, never marked safe.
- Templates use classes only, no inline `style` or `<script>`: the Content Security Policy allows `'self'` only.
- Every default the API or ingest relies on is a database default (`db_default`), because they write SQL
  directly.
- Migrations stay backward compatible with the previous image: add first, remove in a later deploy.
- Hand-written SQL in a migration (`RunSQL`) carries a comment saying why.
- Delete rules (`CASCADE`, `SET NULL`) live in Postgres, set by migration `0002`; Django still records these
  foreign keys as NO ACTION. A migration that alters one of them recreates it as NO ACTION, so it must
  re-apply the rule; `test_every_delete_rule_lives_in_the_database` catches a lost rule.

## Full verification

Same as the repository: see `apps/api/AGENTS.md`, section "Full verification".
