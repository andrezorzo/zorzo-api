# F05-T10: the tool step's 400s (AC6)

Plan: [plan.md](plan.md), Decisions, item 6. The code of step 1 (the `model_call_failed` line names the call, the
entry and the provider's error code) is on the zorzo-api branch `feature/f05-t10-dashboard-and-tool-errors`. The
runs below are the owner's: real free-tier providers, on his machine, with a models file that has no paid entry,
so no billable call can be made.

Status: **runbook ready; runs A, B and C not run yet.**

## Setup (once)

From the zorzo-api worktree of the branch, with Postgres up and the corpus active as in the owner's run of
2026-12-14 (`apps/ingest/AGENTS.md`).

1. **The free-only models file** (`var/` is git-ignored): every stage's paid entry removed, nothing else changed.

   ```bash
   mkdir -p var
   uv run python - <<'EOF'
   import yaml
   config = yaml.safe_load(open("config/models.yaml"))
   for stage in config["stages"].values():
       stage["chain"] = [entry for entry in stage["chain"] if not entry.get("paid")]
   yaml.safe_dump(config, open("var/models.free.yaml", "w"), sort_keys=False)
   EOF
   grep -c "paid: true" var/models.free.yaml   # must print 0
   ```

   The `openrouter` provider stays declared but no entry uses it.

2. **The keys, checked only for being set** (never printed):

   ```bash
   set -a; . infra/.env; set +a
   for k in GROQ_API_KEY GOOGLE_AI_API_KEY; do [ -n "${!k}" ] && echo "$k set" || echo "$k missing"; done
   ```

## Run A: the 15 questions as they are

1. The API on the host (not compose: compose's `MODELS_FILE` is baked into the image), in the shell that loaded
   the keys, with the command of `apps/api/AGENTS.md` "Run the API locally" plus the models file, stdout to the
   log:

   ```bash
   MODELS_FILE=var/models.free.yaml DOMAIN=zorzo DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo \
     APP_ENV=local TURNSTILE_SECRET=1x0000000000000000000000000000000AA \
     SALT_SEED=local-salt-seed-change-me-0123456789 CANARY=local-canary-change-me-0123456789abcdef \
     uv run python -m rag_api > var/tool-step-run-a.log 2>&1
   ```

   The dashboard as in `apps/dashboard/AGENTS.md` ("Serve the pages", port 8001), for the trace pages.
2. The site, in zorzo-site: `npm run serve` (http://127.0.0.1:4173; `/api/*` goes to 8000, `/dash/*` to 8001).
3. Ask the 15 questions of 2026-12-14 on http://127.0.0.1:4173/, one at a time, each to its end. Note each
   answer's trace id (the trace link under it).
4. Stop the API. Read the failures (the local log is the console format, with colors; the line holds no
   question, only these fields):

   ```bash
   sed 's/\x1b\[[0-9;]*m//g' var/tool-step-run-a.log | grep model_call_failed
   ```

   Each line has `stage`, `call` (`tools` is the tool step's call), `provider`, `model`, `error` (`http 400`)
   and, when the provider's body names one, `code` (for example `json_validate_failed`).
5. On each trace page (`/dash/t/<id>`), the `tools` step's row: whether it fell back, and its reason.

### Run A record

| # | trace id | tool step fell back? (reason) |
| --- | --- | --- |
| 1 | | |

`model_call_failed` lines (fields only):

| stage | call | provider | model | error | code |
| --- | --- | --- | --- | --- | --- |
| | | | | | |

Whether the questions themselves go in this record is the owner's call; by default they are numbered and named by
their trace ids.

## Run B: the cap, only when run A's tool-call 400s are `json_validate_failed`

In `var/models.free.yaml` only, set `stages.route.max_tokens` to `400` (twice today's 200). Run the API again as
in run A, with the log to `var/tool-step-run-b.log`, and ask the same 15 questions. Read it the same way.

- The tool-call 400s are gone: the cause is the cap. The fix is `config/models.yaml`'s `route` `max_tokens` at
  400 (plan, step 3, "The cap"), confirmed by the owner in the chat before it changes.
- They remain: the model (plan, step 3, "The model"), or a code that names the schema ("The schema").

### Run B record

| # | trace id | tool step fell back? (reason) |
| --- | --- | --- |
| 1 | | |

| stage | call | provider | model | error | code |
| --- | --- | --- | --- | --- | --- |
| | | | | | |

## Run C: after the fix

The fix applied to `var/models.free.yaml` too (regenerate it from the fixed `config/models.yaml` with step 1 of
Setup), the same 15 questions, log to `var/tool-step-run-c.log`. Expected: no tool-call 400 for the cause found.

### Run C record

| # | trace id | tool step fell back? (reason) |
| --- | --- | --- |
| 1 | | |

| stage | call | provider | model | error | code |
| --- | --- | --- | --- | --- | --- |
| | | | | | |

## Cause and fix

To fill after run A (and B): the cause found, the branch of the plan's step 3 that applies, and the owner's
confirmation.
