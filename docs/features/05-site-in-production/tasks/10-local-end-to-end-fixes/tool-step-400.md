# F05-T10: the tool step's 400s (AC6)

Plan: [plan.md](plan.md), Decisions, item 6. The code of step 1 (the `model_call_failed` line names the call, the
entry and the provider's error code) is on the zorzo-api branch `feature/f05-t10-dashboard-and-tool-errors`. The
runs below are the owner's: real free-tier providers, on his machine, with a models file that has no paid entry,
so no billable call can be made.

Status: **done: runs A and B (2026-12-14), cause found, no fix by the owner's decision; run C not needed.**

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

Run on 2026-12-14 by the owner, with four questions (fewer than the 15 planned), one served from the answer cache.

| # | trace id | tool step fell back? (reason) |
| --- | --- | --- |
| 1 | `09ecd691` | no |
| 2 | `ac46fbf7` | no (the `route` step fell back: `failed`) |
| 3 | `efceb644` | cached: no tool step |
| 4 | `b7874224` | yes (`failed`), answered by gpt-oss-120b |

`model_call_failed` lines (fields only):

| stage | call | provider | model | error | code |
| --- | --- | --- | --- | --- | --- |
| route | route | groq | openai/gpt-oss-20b | http 400 | `json_validate_failed` |
| route | tools | groq | openai/gpt-oss-20b | http 400 | `tool_use_failed` |

Two different codes, both on gpt-oss-20b: the `route` call's structured reply didn't validate, and the tool step's
call produced a tool call Groq couldn't parse. No tool-call 400 was `json_validate_failed`, so run B's condition
is not met as written.

Whether the questions themselves go in this record is the owner's call; by default they are numbered and named by
their trace ids.

## Run B: the cap, only when run A's tool-call 400s are `json_validate_failed`

In `var/models.free.yaml` only, set `stages.route.max_tokens` to `400` (twice today's 200). Run the API again as
in run A, with the log to `var/tool-step-run-b.log`, and ask the same 15 questions. Read it the same way.

- The tool-call 400s are gone: the cause is the cap. The fix is `config/models.yaml`'s `route` `max_tokens` at
  400 (plan, step 3, "The cap"), confirmed by the owner in the chat before it changes.
- They remain: the model (plan, step 3, "The model"), or a code that names the schema ("The schema").

### Run B record

Run on 2026-12-14 by the owner, at the owner's request although run A's tool-call 400 was `tool_use_failed`
(both codes could come from a reply cut by the cap): seven questions, none from the cache (the cap changed the
model config version).

| # | trace id | tool step fell back? (reason) |
| --- | --- | --- |
| 1 | `e72cf4f1` | no |
| 2 | `14b94eb2` | yes (`failed`), answered by gpt-oss-120b |
| 3 | `94498470` | yes (`rate_limited`), answered by qwen3.8-27b |
| 4 | `c1dda59d` | yes (`rate_limited`), answered by gpt-oss-120b |
| 5 | `f3c4da8b` | yes (`failed`), answered by gpt-oss-120b |
| 6 | `aa3a05b7` | no model call |
| 7 | `a2ed2e01` | no model call |

The 400s (the run also logged 14 `http 429`, on every Groq model and stage, with no code):

| stage | call | provider | model | error | code |
| --- | --- | --- | --- | --- | --- |
| judge | verify | groq | openai/gpt-oss-120b | http 400 | `json_validate_failed` |
| route | tools | groq | openai/gpt-oss-20b | http 400 | `tool_use_failed` |
| route | tools | groq | openai/gpt-oss-20b | http 400 | `tool_use_failed` |
| route | tools | groq | openai/gpt-oss-20b | http 400 | `json_validate_failed` |

At twice the cap, the tool step's call on gpt-oss-20b still fails with a 400 (three times in seven questions,
both codes), while its `route` calls had none (one `json_validate_failed` in run A's four). The cap is not the tool
step's cause: gpt-oss-20b's tool calls are (plan, step 3, "The model").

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

**Cause:** gpt-oss-20b, the `route` chain's first entry, writes tool calls Groq refuses (`tool_use_failed`, and
`json_validate_failed` on the tool call), at the cap of 200 and at 400 alike (runs A and B). Its `route` calls
don't fail that way, and in F02-T14's round 1 it was the best `route` model by far (4.2% failures against 26.9%
for gpt-oss-120b and 24.2% for qwen3.8-27b), so the plan's branch "The model" (gpt-oss-120b first in the whole
chain) would trade the tool step's 400s for a worse `route`.

**Fix: none; the owner keeps the chain as it is (2026-12-14).** A failed tool call falls back to the next entry,
which writes it correctly, and the answer is checked as any other: the cost is time and free quota, not quality.
From the traces of 2026-12-14, the tool step's median is 0.67 s without a fallback and 1.50 s after a 400
(3.4 s at most); with about half the tool calls failing, that is about 0.4 s per question. A 400 doesn't cool the
entry, so every tool step tries gpt-oss-20b first, and the fallback spends gpt-oss-120b's quota, which also serves
the answer and the check. The dashboard's Fallback share shows it, which the owner keeps as a live demonstration of
the fallback (he may explain it in a blog post). A tool step with its own chain, the fix if this changes, changes
the models config's schema and LLD 6.3: a new task then. The cap stays at 200: 400 didn't clear the tool step's
400s and spends more quota.

