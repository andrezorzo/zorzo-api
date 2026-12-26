# 37: A question in flight shows, and holds the box

**Status:** in progress

**What to build:** Two visible fixes on the home page's question box and answer panel in zorzo-site, from the
owner's use of the live site (2026-12-25):

- **The box takes a second question while the first runs.** Sending a question while one streams aborts the first
  and starts the new one (zorzo-api LLD "Front against the API", "Asking": a new question cancels the current
  stream; zorzo-site `ask.js`, `reset()`), and nothing on the box says a question is running: the field and the
  button stay enabled, with no spinner and no `aria-busy`. The box holds while a question runs, shows that it is
  working, and frees itself on every way the question ends.
- **The visitor doesn't see that something started.** The telemetry box (`.telemetry`) opens over the brain on a
  light, translucent gradient, away from where the visitor typed, so a visitor may take a while to notice the
  question is being processed. A clear "working" sign sits where the visitor is looking.

**Decisions owned:**
- What holds while a question runs (the field, the button, the example and suggestion buttons) and whether the
  visitor can stop it (a stop control, or "New conversation" as the only way), replacing the LLD's "a new
  question cancels the current stream".
- The working sign: what it is (a spinner on the button, a line in the box or the panel), where it sits, and
  whether the telemetry box changes place or look.
- What frees the box: the answer, a failure of each kind (`invalid`, `bot`, `limited`, `offline`, `dropped`,
  `failed`), a block, a decline, "New conversation", and the stream left without `done`.

**Decisions consumed from other tasks:** zorzo-api LLD "Front against the API" (asking, reactions);
zorzo-site LLD's `ask()` errors; F05-T18's answer panel layout.

**Blocked by:** none.

- [ ] **AC1** · While a question runs, the box takes no second question and shows it is working (`aria-busy`,
  the sign this task sets); every way the question ends frees it, checked in the browser tests with a fake stream
  for each ending.
- [ ] **AC2** · On desktop and at 390 px wide, a visitor sees the working sign where they typed as soon as the
  question is sent, checked in the owner's visual check (screenshots in this folder).
- [ ] **AC3** · zorzo-api LLD "Front against the API" ("Asking") and zorzo-site LLD match what was built.
