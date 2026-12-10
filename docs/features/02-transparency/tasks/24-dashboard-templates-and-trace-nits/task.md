# 24: Dashboard templates and trace nits

**Status:** in progress

**What to build:** Nothing a visitor sees changes: the code of the dashboard's templates and trace rendering gets
the review nits recorded against it fixed, so later tasks start from code that reads the way the reviews asked.
The items come from every `review-nits.md` under `docs/features/` (table rows and bullets alike) whose file is
under:

- `apps/dashboard/` templates (`*.html`), the trace and tool-step rendering (`trace_tools.py`), `styles.css`,
  and the activity and sources pages;
- the trace page's code in `views.py`: the seven trace-page items (owner's decision, 2026-12-10).

An item marked fixed, obsolete or dropped is already closed. An item task 18 moved out is not this task's. A nit
is a cleanup: if fixing one would change behavior, it goes to F02-T32 instead (owner's decision, 2026-12-10). Added after the
breakdown, from the count of 2026-12-08 (about 520 live items across 38 files; owner's decision, 2026-12-08).

**Named items from task 18** (owner's decision, 2026-12-09; behavior changes approved):
- F02-T01: the trace page numbers citations by retrieval position while the site numbers them by first use; the
  trace page numbers them by first use, as the site does (behavior change).
- F04-T01 and F02-T29 `services/trace.py`: a tool call the deadline cuts leaves no span and isn't in `cut`; list
  unended calls in `cut` as `tool` (behavior change).

**Decisions owned:**
- For each item: fix it, or mark it obsolete with the reason (the code moved, the case no longer exists).

**Decisions consumed from other tasks:**
- Which items are not cleanup (bugs, behavior changes, items a plan left to the owner) and leave the cleanups (18).

**Blocked by:** 18 Triage of the review items that aren't nits.

- [ ] **AC1** · Every open item in scope is fixed; kept, with the reason (the item's own condition is not met); or
  marked obsolete, with the reason, in the `review-nits.md` it came from, each with this task's id (owner's
  decision, 2026-12-10).
- [ ] **AC2** · No behavior changes: the full verification passes with no test's expected value changed, except
  a test the item itself asked to strengthen or one a named item's approved behavior change needs (owner's
  decision, 2026-12-10).
- [ ] **AC3** · The trace page numbers a published claim's citations by first use, as the site does, and lists
  the sources in number order (LLD "Dashboard pages", "Citation numbers on the trace").
- [ ] **AC4** · A tool call the deadline cut is listed in the stored trace's `cut` as `tool`, and the trace page
  still shows one cut row per cut call.
