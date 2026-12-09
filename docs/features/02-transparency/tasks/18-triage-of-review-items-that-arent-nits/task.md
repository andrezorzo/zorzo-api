# 18: Triage of the review items that aren't nits

**Status:** in progress

**What to build:** The review items recorded as nits that are really bugs, behavior changes or decisions a plan
left to the owner each get André's decision before any cleanup touches them: fix (a new task, or a later
cleanup when the fix is small and he says so), accepted risk (the task's residual-risk file), or dropped. Found
in the count of 2026-12-08 (owner's decision, 2026-12-08). The known items, by source task:

- F01-T15: indexes on the retention tables, deferred until a table passes about 100k rows.
- F02-T01: UUID spellings give several edge-cache keys; `/dash/t/a/b` answers 404 without the notice page and
  header; the local `APP_ENV` leaves CSP off and shows the debug page.
- F02-T04: a write error in the redaction hook fails the eval run; the canary check also runs on the stored
  question (false fails).
- F02-T07: a blank `MODELS_FILE=` fails core.
- F02-T09: `<tr id="{{doc_key}}">` can collide with another id (the plan fixes the bare target).
- F02-T10: the traces list loads whole payloads and raises on a payload that isn't an object.
- F02-T13: a degraded or unscored case can carry a "question shown" label; the NVIDIA key rules differ between
  runtime and tests.
- F02-T14: `Completion.record` can re-tag another gateway's record; a Playwright test flaked once.
- F02-T15: the nightly budget's margin counts settled cost, not reservations; `rag_evals.agreement` needs
  `DATABASE_URL` without opening the database.
- F03-T01: `previous_run` can pick a never-live candidate's run, and skips a run with an equal `created_at`
  (plan-fixed).
- F03-T02: a run stored before the column shows the failures list wrongly.
- F03-T05: an adversarial leak is reported twice in the alert.
- F03-T06: the pull rejects a reply with a pending run count and null figures; the stored `to` clock has no end
  bound; no `LANGSMITH_PROJECT`, so traces go to `default` (all three plan-fixed, for the owner); an index on
  `ExternalSnapshot` needs a migration.
- F04-T01: tool titles enter the `$tools` slot unescaped; a tool call cut at the deadline leaves no span.
- F04-T02: the tool search re-embeds and repeats `retrieve`; `ContactOptions` has a hard-coded timeout; the
  items marked plan-fixed (sse-v1).
- F04-T05: the `AGENTS.md` exit-1 list (a high-tier edit).
- F04-T07: `_mark` treats only degraded and error as failed to measure; the `untraced` term in the guard-layer
  condition is a no-op; runs stored before the fix keep the old value under the new description.
- F04-T08: `hidden_cases([run])` reads only the current run, so it disagrees with `/dash/evals`.

**Decisions owned:**
- Each item's fate, and the tasks the fixes become.
- Which items in the `review-nits.md` files are this kind: the list above, plus any a cleanup task sends back.

**Blocked by:** none.

- [x] **AC1** · Every item above, and every item a cleanup sends back, has André's decision recorded in the
  `review-nits.md` it came from (fix in task N, accepted risk, or dropped), with this task's id.
- [x] **AC2** · Each fix becomes a task in its feature's `tasks/` folder, or a named item of a later cleanup; each
  accepted risk is in its task's residual-risk file.
- [ ] **AC3** · Once F05-T01 merges, the review items on the zorzo-site files it retires are marked obsolete:
  `tools/build_posts.py` and its test, `docgen.py` (F02-T14), `tools/build_sections.py`, its test and
  `corpus-sections.yml` (F02-T02), and the in-place language switch in `ask.js` and `guard.spec.ts` (F04-T08).
  `blog.spec.ts` is kept and pointed at the built blog, so its items are checked again after the merge rather
  than marked obsolete (owner's correction, 2026-12-09).
