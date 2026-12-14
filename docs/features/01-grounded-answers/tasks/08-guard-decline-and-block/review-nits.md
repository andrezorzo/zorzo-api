# Review nits left for later

Findings the F01-T08 reviews rated as nits (or as test-strength issues), left out of the PR on purpose:
none of them changes behaviour today. A later cleanup task picks them up. Accepted security gaps are not
here; they are in `link-and-canary-residual-risk.md`.

Each item ends with its status after the F01 nit cleanup (2026-11-28): fixed, with the pull request;
obsolete or dropped, with why; or deferred, with where it goes. The ids are the cleanup triage's.

## Agent run and guard

- `packages/core/src/rag_core/agent/nodes.py` `_block`: `settled = "blocked"` is set before the defense row is
  written and `Blocked` is sent; if `defenses.record` ever raised, `done{blocked}` would go out with no
  `blocked` event. Send `Blocked` first, or guard the record call.
  **Status (T08-1):** fixed in zorzo-api #50.
- `packages/core/src/rag_core/agent/nodes.py` `answer_step`: the sentinel is tested with
  `isinstance(answer, str)`; `answer == LEAKED` says what it means. `publish_claims` is only used in the
  module (`_publish_claims`), and its docstring's "the one way" is not enforced.
  **Status (T08-2):** fixed in zorzo-api #50.
- `packages/core/src/rag_core/agent/nodes.py` `_stream_draft`: a canary found in a middle chunk ends the
  stream before any `Completion`, so that call's tokens and cost never reach the trace. Record the gateway's
  reserved estimate on abort, or accept it.
  **Status (T08-3):** dropped: the gateway settles the closed stream as for a visitor who left, so the budget
  stays right; only the blocked run's trace misses that call's tokens.
- `packages/core/src/rag_core/agent/nodes.py` `_send_draft`: streamed `token` text has the canary check and the
  hold-back but no `links_allowed`; a bad link in a draft is shown until verification replaces it. The page
  shows text, never a link.
  **Status (T08-4):** dropped: a note; the page shows draft text, never a link, and verification replaces it.
- Consider one `ctx.block(layer, category, message)` helper and a per-outcome table next to `NO_USAGE_OUTCOMES`
  (usage sent, suggestion offered) instead of `("abstained", "declined")` in `graph.py` and `settled` set at
  each early end.
  **Status (T08-5):** dropped: three call sites; revisit if a fourth outcome appears.
- `packages/core/src/rag_core/services/retrieval.py`: `vectors: MutableMapping` is threaded through
  `retrieve` → `search` to keep one embedding per run; a `ctx.query_vector` (or `search` returning the
  vector) is simpler. Left for F01-T09, which reuses the vector.
  **Status (T08-6):** obsolete: F01-T09 settled the design on `ctx.vectors` (every embedded text, reused by
  retrieval and the suggestion).
- `packages/core/src/rag_core/agent/graph.py` `_suggestion`: a declined run has no retrieval vector, so the
  suggestion pays one embed round-trip after the outcome is decided; it could start at route time.
  **Status (T08-7):** dropped: one embed on a decline only, after the outcome; starting it at route time adds
  concurrency for a rare path.
- `packages/core/src/rag_core/services/guard.py` `check_input`: a `-inf` score passes like any score; a
  probability outside [0, 1] could only come from a broken classifier, so it could be an error.
  **Status (T08-8):** dropped: `softmax_malicious` already guarantees [0, 1]; making out-of-range an error
  would turn a fail-closed block into a fail-open.
- `packages/core/src/rag_core/adapters/prompt_guard.py` `softmax_malicious`: `reshape(-1)` doesn't check that
  exactly two logits remain (a batch or another export shape gives a wrong probability); very large finite
  logits raise numpy's overflow warning (`np.errstate(over="ignore")`); `other` can be inlined.
  **Status (T08-9):** fixed in zorzo-api #51.
- `packages/core/src/rag_core/services/guard.py` `_squash_char`: `@cache` is unbounded; `lru_cache(maxsize=…)`.
  **Status (T08-10):** fixed in zorzo-api #52.
- `packages/core/src/rag_core/services/guard.py` `_LINK_FRAGMENT`: broader than the link matcher needs
  (`data:` with no media type, `www` with no dot, `http:` with no destination), so a claim with an undoubled
  JSON backslash and prose like "Key data: …" is refused. Require each branch's continuation.
  **Status (T08-11):** dropped: it errs on the fail-closed side and needs a stray control character to
  trigger; not worth touching a security regex.
- `packages/core/src/rag_core/services/guard.py`: the comment above `_LINK_FRAGMENT` states the argument
  backwards. Removing a control character does join fragments; what holds is that drawing one as a gap or a
  glyph only splits text, so the fully joined text holds every fragment any drawing shows.
  **Status (T08-12):** fixed in zorzo-api #52.
- `apps/api/src/rag_api/settings.py`: the canary format is checked by two regexes plus a recount, and
  `CanaryWatch.__init__` raises again on an empty squashed canary, which settings already rule out.
  **Status (T08-13):** fixed in zorzo-api #52 (`CanaryWatch` keeps its own empty check, a core invariant the
  evals use too).
- `apps/api/src/rag_api/main.py` startup: when `classifier.warm` raises, `asyncio.gather` doesn't cancel the
  other warm-ups, which keep running past `db.close`. Use a TaskGroup.
  **Status (T08-14):** fixed in zorzo-api #52.
- `packages/core/src/rag_core/services/gate.py`: a 429 or a failed bot check queues two background inserts
  (event log and defense log, 1000 pending each); the comment "no trace id, since a refused request has no
  trace" sits next to a row that carries one; ruff left a trailing comment on a closing paren (lines 75–77,
  and `ask.py` 176–178).
  **Status (T08-15):** fixed in zorzo-api #52 (the two inserts are a note).
- `domains/zorzo/src/domain_zorzo/domain.yaml`: the comment says a claim with a link outside the allowlist "is
  removed"; it is sent `unsupported`.
  **Status (T08-16):** fixed in zorzo-api #51.

## Tests

- `tests/core/test_guard.py`: `test_a_control_character_stays_a_link_boundary` and
  `test_a_control_character_inside_a_link_hides_nothing` now pass through the control-character refusal
  before the link regex runs; merge them into one test. `test_a_control_character_beside_an_allowed_link_is_refused`
  also asserts that tab and newline pass; split it.
  **Status (T08-T1):** fixed in zorzo-api #51.
- No test drives `cite`, `apply_verdicts` and `enforce_links` with a control character per verdict
  (supported, partial kept text, unsupported, gap).
  **Status (T08-T2):** fixed in zorzo-api #51.

## Records

- `link-and-canary-residual-risk.md`: name the exact fragment list (`//`, `www`, `javascript:`, `vbscript:`,
  `data:`, `http(s):`) and say format characters are removed before the fragment search too.
  **Status (T08-R1):** fixed in zorzo-api #51.

## zorzo-site (the AC5 part)

- `assets/js/ui/ask.js` `showAbstention` / `showDecline`: they still append `contactNote()` while `render`
  appends the `.ans-contact` list, so the same contact link can show twice.
  **Status (T08-S1):** fixed in zorzo-site #12.
- `assets/js/ui/ask.js` `showBlocked`: "A mistake? Get in touch" links to `#contact`, not to the
  `done.contact` options the LLD reactions table names.
  **Status (T08-S2):** fixed in zorzo-site #12.
- `assets/js/ui/ask.js` `suggestionNote`: one suggestion is introduced with the plural "Try one of these:";
  add a singular i18n key.
  **Status (T08-S3):** fixed in zorzo-site #12.
- `assets/js/ui/ask.js` `render`: the drafted-answer-with-no-claims branch writes `t().error` by hand; going
  through `showFailure` would give it the warn style, the trace link and no contact links, like every other
  failure.
  **Status (T08-S4):** fixed in zorzo-site #12.
- `assets/js/i18n.js`: the block-message lookup is a plain object (`{…}[category] ?? fallback`), so a
  category like `constructor` would print inherited text (rendered with `textContent`, so cosmetic). Use a
  `Map` or `Object.hasOwn`.
  **Status (T08-S5):** fixed in zorzo-site #12.
- `index.html`: "Built with Llama" bypasses the bilingual rule; if the license wants the exact English phrase,
  say so in a comment or the site LLD.
  **Status (T08-S6):** fixed in zorzo-site #12.
- `tests/e2e/fixtures.ts`: the comment on hand-written streams doesn't list `blocked.sse`,
  `blocked-output.sse` and `contact.sse`.
  **Status (T08-S7):** fixed in zorzo-site #12.
- `tests/e2e/guard.spec.ts`: no test for the contact links after a degraded reply with no hits, nor for no
  `.ans-contact` on a failure. The offline-suggestion test swaps the health route while the first check may
  still be queued, and proves "no request" with a fixed 300 ms wait; asserting `#q` is unchanged is
  synchronous.
  **Status (T08-S8):** fixed in zorzo-site #12.
- `tests/e2e/health.spec.ts` ("goes offline and recovers by itself", "shows the degraded notice from health")
  fails now and then under the full parallel suite, on `main` too (seen 2 of 3 full runs on 2026-11-28).
  **Status (T08-S9):** fixed in zorzo-site `bugfix/health-spec-flake`. The offline test's fake clock ran in real
  time and `runFor` fired every animation frame of the brain, starving the next test; the clock is now paused
  and moved with `fastForward`, and the test counts health checks.

### From the cleanup reviews (zorzo-site)

These were found while reviewing the cleanup itself; they are open.

- `docs/lld.md` (around line 124): "no separate #contact note", but `contactLinks` falls back to one `#contact`
  link when `done` sends no options; say so.
  **Status (F02-T28):** fixed in zorzo-site #32
- `docs/lld.md` (around line 129): the synthesized-failure rule omits the `notice !== "no_context"` exception.
  **Status (F02-T28):** fixed in zorzo-site #32
- `tests/e2e/guard.spec.ts` offline-suggestion test: the comment "stub answers on the next task" is inaccurate
  (the token is already in hand); a residual CDP ordering race on `page.on("request")`: count through
  `page.route` or an `addInitScript` fetch counter if it ever flakes.
  **Status (F02-T21):** fixed: the comment is corrected; the CDP race part is kept, since `guard.spec.ts` passed 3 of 3 repeats, in zorzo-site #<n>.

## From the cleanup reviews

These were found while reviewing the cleanup itself; they are open.

- `packages/core/src/rag_core/agent/nodes.py` `_block`: after the reorder, if `sink.record(Blocked)` raises,
  `defenses.record` is skipped (no defense row or count). Practically unreachable (a `put_nowait` queue behind
  the guarded `FanOutSink`); an optional `try/finally`.
  **Status (F02-T27):** sent to F02-T32: with a `try/finally`, a defense row would be stored when the `blocked` event failed.
  **Status (F02-T32):** dropped: practically unreachable
- `apps/api/src/rag_api/main.py` `_warm_up`: re-raises `group.exceptions[0]`; if several warm-ups ever raise, it
  may not be the classifier's error (today only the classifier raises).
  **Status (F02-T28):** fixed in zorzo-api #208 (`_warm_up` raises the classifier task's own error).

## From the bugfix reviews

Found while reviewing the `health.spec` flake fix (zorzo-site) and the hung-search test fix (zorzo-api); they
are open.

- zorzo-site `tests/e2e/health.spec.ts`: the comment's "about 1800 software-WebGL renders" is an unverified
  number; say "every animation frame".
  **Status (F02-T21):** fixed: the comment says "every animation frame", in zorzo-site #<n>.
- zorzo-site `tests/e2e/health.spec.ts`: `pauseAt(start + 1_000)` uses an arbitrary offset; `start` is enough.
  **Status (F02-T21):** fixed: `pauseAt(start)`, in zorzo-site #<n>.
- zorzo-site `tests/e2e/health.spec.ts`: "shows the degraded notice from health" is unchanged; its flake was
  put down to the offline test starving the worker. If it flakes on its own, look again.
  **Status (F02-T21):** kept: no flake on its own since the T08-S9 fix (`--repeat-each=5`: 50 of 50 passed).
- zorzo-site `tests/e2e/health.spec.ts`: the fetch-counter init script's URL line is longer than the file's other
  lines; split it.
  **Status (F02-T21):** fixed: the init-script URL line is split, in zorzo-site #<n>.
- `tests/api/test_ask.py` `test_sends_pings_while_idle` and `test_streams_an_error_then_done_on_a_bug` still swap
  `app.state.embedder`, while the cache and suggestions keep the startup embedder: if the fake gateway ever
  returned a valid route they would go vacuous (the hung-search trap). Patch `embed` on the one embedder with
  `monkeypatch.setattr`.
  **Status (F02-T21):** fixed: both tests patch `embed` on the one embedder with `monkeypatch`, in zorzo-api #<n>.
- `tests/api/test_ask.py`: optional, tie `HANG_S` to the deadline (for example `100 * HUNG_DEADLINE_S`).
  **Status (F02-T21):** fixed: `HANG_S = 100 * HUNG_DEADLINE_S`, in zorzo-api #<n>.
