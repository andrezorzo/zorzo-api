# Plan for F05-T37: A question in flight shows, and holds the box

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

What the code holds today (zorzo-site `src/scripts/ui/ask.js`): `run(question)` starts with `reset()`, which
aborts the question in flight (`current?.abort()`), so a second submit, an example or a suggestion click cancels
the first question and asks the new one. Nothing marks the box while a question runs: `#q` and `#askGo` are
disabled only by `setHealth` while offline, and the only sign of work is the steps panel (`#telemetry`), placed
by `placeTele()` next to the brain region the answer comes from, on a translucent gradient. A question ends in
one of these ways: the panel renders (straight after the stream when a draft opened it, or after the token
flight's `landed` callback otherwise), an `invalid` (422) message under the box, or a stop: the steps panel's
×, the answer panel's close and "New conversation" (`stop()` / `closePanel()`, which call `reset()`).

## Criteria

### AC1

**Mark:** Playwright test

**Scenario:** Given the home page with a question whose stream stays open, when the visitor presses Enter again,
clicks an example or the send button, then no second request is sent, the form has `aria-busy="true"`, the send
button is disabled and shows the working sign, and the field keeps the question; and when the question ends (a
full answer, an abstention, a decline, a block, an `error` event, a stream cut before `done`, a 422, a second
403, a 429, a 503, the steps panel's ×, "New conversation"), the form is no longer busy and the field and the
button are enabled again (or stay disabled by the offline state after a 503, with `aria-busy` gone).

**Planned test:** Playwright, `tests/e2e/busy.spec.ts`: "a running question holds the box" (held-open route,
Enter, example click, no second request) and "every ending frees the box" (one case per ending, the route
fulfilled with the recorded stream or status, or the stop clicked); `tests/e2e/ask.spec.ts` "a new question
cancels the current one" becomes "a stop cancels the question in flight" (the × aborts the request; the next
question is sent and answered).

### AC2

**Mark:** human review

**Scenario:** Given the site running locally with a slow stream, when the owner sends a question on desktop
(1440 × 900) and at 390 × 844, then the working sign shows on the box at once, before the steps panel fills,
and it goes when the answer shows. Screenshots of both widths while busy, in this folder
(`busy-desktop.png`, `busy-phone.png`), with the owner's verdict.

### AC3

**Mark:** document

**Scenario:** The reviewer reads zorzo-api LLD "Front against the API" ("Asking") and zorzo-site LLD section 2
("Modules", the ask rules) and finds the rules of this plan's decisions 1 to 5: the box held while a question
runs, the stops, the working sign and what frees the box, with no text left saying a new question cancels the
current one.

## Contract

The contract doesn't change. No route, event or table; the request and the stream are the same.

## Contract verification

None: no contract item.

## Decisions

1. **What holds.** From `run()`'s start (before the bot-check token) until the question ends, the box is busy:
   the form gets `aria-busy="true"` and the class `is-busy`; the send button is `disabled`; the field becomes
   `readOnly` (not `disabled`: it keeps its text readable and its focus, and a phone keeps its keyboard); the
   submit handler, the example buttons (under the box and in the panel) and the suggestion ignore a question
   while busy, and the stage gets `is-asking`, which dims the example and suggestion buttons and sets
   `aria-disabled="true"` on them. Why: one question at a time is what the visitor expects; today a second
   Enter silently throws the first answer away.
2. **The stops stay, no new control.** The steps panel's ×, the answer panel's close and "New conversation"
   still stop the question (they abort the stream, as now) and free the box. No stop button on the box: before
   the panel opens, the × is beside the steps; after, the panel's close is. A stop on the box would be a second
   meaning for the send button.
3. **The working sign is on the box.** While busy, the send button's `↵` gives way to a small spinning ring in
   mint, and the box's border turns mint and breathes (opacity, 1.6 s); its accessible name becomes "Answering…"
   / "Respondendo…" (i18n key `hero.answering`), and the form's `aria-busy` tells assistive technology. With
   `prefers-reduced-motion`, the ring doesn't spin and the border doesn't breathe: a still ring and a mint
   border. Why there: the visitor's eyes are on the field they just typed in, on desktop and on a phone, and
   the brain can't be counted on (a page without 3D has no flight and no placed steps panel).
4. **The steps panel stays where it is.** It follows the region the answer comes from by design (zorzo-site LLD
   section 2); the sign on the box answers "nothing seems to happen", so the panel's place and look don't change.
5. **What frees the box.** One function, `idle()`, clears every mark of decision 1, called: when the panel has
   rendered (the draft path, and the flight's `landed` callback, so the box frees when the answer shows, not
   before the tokens land); on an `invalid` failure, together with its message, so the visitor can fix the
   question at once; and in `reset()`, so every stop frees it. A stream cut before `done` and an `error` event
   end in the render path. `setHealth` keeps its own rule: offline disables the field and the button whatever
   the busy state, and coming back online enables them only when not busy (`disabled = offline || busy`).
6. **The flight and the panel's effects are unchanged.** A question can no longer be replaced while running, so
   the `signal.aborted` checks stay only for the stops.

## Files and interfaces

- zorzo-site `src/scripts/ui/ask.js`: `busy` state; `setBusy(on)` (decision 1 marks, decision 3 label) and
  `idle()`; `run()` sets busy at its start and frees on the endings of decision 5; the submit handler, `submit()`
  (examples, suggestions) return while busy; `reset()` calls `idle()`; `setHealth` uses `offline || busy`.
- zorzo-site `src/styles/styles.css`: `.ask.is-busy` (border, breathing), the button's ring, `.stage.is-asking`
  example and suggestion buttons dimmed; a `prefers-reduced-motion` rule.
- zorzo-site `src/i18n/en.json`, `src/i18n/pt.json`: `hero.answering`.
- zorzo-site `tests/e2e/busy.spec.ts` (new), `tests/e2e/ask.spec.ts` (the cancel test, below).
- zorzo-site `docs/lld.md`, section 2 (Documents updated).

## Existing tests that change

`tests/e2e/ask.spec.ts` "a new question cancels the current one": a second question no longer cancels the
first (decision 1). It becomes "a stop cancels the question in flight": the steps panel's × aborts the open
request, and the next question is sent and answered. Other tests that ask two questions in a row
(`conversation.spec.ts`, `answer.spec.ts`) already wait for the first answer before the second; any that
doesn't waits for the form's `aria-busy` to go.

## Data change

None.

## Documents updated

- zorzo-api `docs/lld.md`, section "Front against the API", "Asking": "A new question cancels the current
  stream" becomes the busy rule (one question at a time, the working sign on the box, the stops abort the stream).
- zorzo-site `docs/lld.md`, section 2 "Modules" (the ask rules): the busy state, its sign, the stops and what
  frees the box (decisions 1 to 5); `ask()`'s abort line reads "an abort (a stop)". Committed in the zorzo-site
  pull request's first commit, since the plan commit is zorzo-api's.
