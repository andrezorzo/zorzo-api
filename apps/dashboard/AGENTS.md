# AGENTS.md — apps/dashboard

Django: the public `/dash` pages (the `pages` app, from F02), the owner's admin under `/dash/admin/` (F02-T10,
served only by the admin process, `DASH_ADMIN=on`) and the `data` app, which owns the schema of the whole
system (LLD "Data"); Django's own admin, auth, contenttypes and sessions tables come from those apps'
migrations, run by the same `migrate`. It never imports `core` (ADR 0015).

## Commands

Run from the repository root, with Postgres up.

| What | Command |
| --- | --- |
| Apply migrations | `APP_ENV=local DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo uv run python apps/dashboard/manage.py migrate` |
| Create a migration | `APP_ENV=local DATABASE_URL=… uv run python apps/dashboard/manage.py makemigrations data -n <what_changes>` |
| Run the retention job (LLD "6.11 Retention"; nightly on the VPS through `infra/systemd/`) | `APP_ENV=local DATABASE_URL=… uv run python apps/dashboard/manage.py retention` |
| Serve the pages (http://127.0.0.1:8001/dash/, /dash/evals, /dash/defenses, /dash/sources and /dash/t/<id>; in compose, the `dashboard` service) | `APP_ENV=local DATABASE_URL=… uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8001 rag_dashboard.wsgi:application` |
| Serve the owner's admin (http://127.0.0.1:8002/dash/admin/; in compose, the `dashboard-admin` service; on the VPS, reached only through the SSH tunnel) | `APP_ENV=local DATABASE_URL=… DASH_ADMIN=on uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8002 rag_dashboard.wsgi:application` |
| Reach the owner's admin on the VPS through the SSH tunnel (from the owner's machine; then browse http://127.0.0.1:8002/dash/admin/; the admin's cookies have their own names, so another Django app on 127.0.0.1 doesn't overwrite them, LLD "3. Security", admin) | `ssh -N -L 8002:127.0.0.1:8002 zorzo@<vps>` |
| Make the owner's staff account (on the VPS; the password is typed at the prompt, never in an env file or the shell history) | `docker compose run --rm dashboard python apps/dashboard/manage.py createsuperuser` |
| Change its password (the admin offers no password change) | `docker compose run --rm dashboard python apps/dashboard/manage.py changepassword <user name>` |
| Compile the translations after editing `pages/locale/pt/LC_MESSAGES/django.po` (commit the `.po` and the `.mo`; the image has no `gettext`) | `cd apps/dashboard/pages && APP_ENV=local DATABASE_URL=… uv run python ../manage.py compilemessages` (needs GNU gettext); without it, `uvx --from babel==2.17.0 pybabel compile -i locale/pt/LC_MESSAGES/django.po -o locale/pt/LC_MESSAGES/django.mo` |
| Page tests (Django's test client, in-process, against the database the real API or ingest writes) | `uv run pytest tests/dashboard/test_*_page.py -q` |
| Evals page tests (F03-T01: `corpus_versions`, `eval_runs` and `eval_results` rows seeded by SQL; F03-T05: `pre_release` and `nightly` runs, the live block's freshness against the database's clock) | `uv run pytest tests/dashboard/test_evals_page.py -q` |
| Defenses page tests (F04-T08: `defense_events`, `corpus_versions`, `eval_runs` and `eval_results` rows seeded by SQL) | `uv run pytest tests/dashboard/test_defenses_page.py -q` |
| Pull the external snapshots (every `SNAPSHOT_INTERVAL` on the VPS through `infra/systemd/`; which key each source needs: LLD "7. Background processes" and "9. Values and configuration", "Environment variables") | `APP_ENV=local DATABASE_URL=… uv run python apps/dashboard/manage.py pull_snapshots` |
| Admin tests (the login, the removal action, the read-only tables and the public 404) | `uv run pytest tests/dashboard/test_admin.py -q` |
| Retention, snapshot pull and unit tests | `uv run pytest tests/dashboard tests/infra -q` |
| Schema tests | `uv run pytest tests/schema -q` |
| Browser check of the visual layer (manual, not in CI; needs a running dashboard on a database seeded by `tools/browser-check/seed.py`: create, migrate, seed and serve as in `docs/features/02-transparency/tasks/11-visual-layer/manual-check.md`, "Setup") | once: `cd tools/browser-check && npm ci && npx playwright install chromium`; then, in `tools/browser-check`, `node check.mjs <base-url> <trace-id> --expected <file>` (the trace id and the expected-values file are what `seed.py` prints; without `--expected` the plotted values aren't checked; screenshots to `--out <dir>`, default a new folder under the OS temp dir; exits 1 on any FAIL) |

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
