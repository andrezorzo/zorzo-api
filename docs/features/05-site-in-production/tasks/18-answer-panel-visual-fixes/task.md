# 18: The answer panel reads well on a phone and beside the steps panel

**Status:** in progress

**What to build:** Two visible fixes on the answer panel, moved here from F05-T17 by the owner (2026-12-17), each
with the owner's visual check:

- **Small text on a phone (F02-T37 review nit):** `.ans-contact` and `.answer header .ans-restart` are sized
  `calc(11 * var(--px))` with no phone rule, about 3.4 px at 390 px wide. They get a readable size in the phone
  block, as the other answer texts have.
- **The card over the steps panel (F05-T10 review nit):** since F05-T10 a chunk card draws above the panels; with
  the answer open on desktop it can cover the steps panel, whose text shows through the card's glass and makes the
  card hard to read. Either a more opaque card background, or the card kept clear of the steps panel's box.

**Decisions owned:**
- The phone size of the two texts.
- The card fix: a more opaque background, or a position that keeps it clear of the steps panel.

**Decisions consumed from other tasks:** none.

**Blocked by:** none.

- [ ] **AC1** · At 390 px wide, the answer's contact options and restart link are at least the size of the
  panel's other secondary text, checked in the browser tests and in the owner's visual check.
- [ ] **AC2** · With the answer open on desktop, a chunk card is readable wherever it opens, checked in the owner's
  visual check (screenshots in this folder).

## Plan

**Size: small.** The code is zorzo-site's only (`src/styles/styles.css`, `tests/e2e/answer-layout.spec.ts`); no route,
event, table, environment variable or configuration value changes, no dependency is added, and nothing is in the
high tier (style and a test: medium). No LLD rule changes: zorzo-site's `docs/lld.md` records neither the answer
panel's font sizes nor the card's fill, and its "Chunk card" rule (placed by the hub card's rules, right of the
panel on desktop with the answer open, drawn above the panel at `z-index` 7, so on a phone it may cover the panel
until closed) stays true word for word, since the fix keeps the card's place and layer and changes its fill only
(decision 3).

### What the code does today

- **The two texts.** `.answer header .ans-restart` ("New conversation", `#ansNew`) and `.ans-contact` (the contact
  options after every reply, `ui/ask.js` `contactLinks`) are `calc(11 * var(--px))`, with
  `--px: min(100vw / 1280, 100svh / 716)`. At 390 × 844 that is 11 × 0.3047 = 3.35 px. The phone block
  (`@media (max-aspect-ratio: 17/20)`) gives the panel's other secondary text a fixed 12 px: `.ans-note` (the notes
  and the trace link), `.src-top` (a source's number and title), `.src-link` (its link), and, in its own one-line
  block after the phone block, `.ans-sources h4` (the "Sources · n" heading). On desktop at 1440 × 900 the two texts
  are 11 × 1.125 = 12.4 px, like the notes.
- **The card and the steps panel on desktop.** With the answer open, the card's left edge stays right of the answer
  panel (`hubs.js` `place()`, `PANEL_GAP` 8 px) and the steps panel sits in the top-right corner, its left edge at
  least 24 px right of the answer panel and its top at 8 % of the height (`ask.js` `placeTele()`). So both live in
  the same strip right of the answer panel, and a card near the top overlaps the steps panel; the card draws above
  it (`z-index` 7 over 5). The card's fill is glass, `linear-gradient(160deg, rgba(40, 56, 88, .55),
  rgba(12, 18, 34, .7))` with an 8 px blur: 45 % (top) to 30 % (bottom) of what is under it shows through, enough for
  the steps panel's bright lines to read through the card's own text (F05-T10's `brain-card-desktop.png`, the
  "before"). The steps panel stays open on desktop after the answer (only the phone hides it), and the card's place
  follows its point every frame, while the steps panel's left edge follows its own anchor points every frame.

### AC1

**Mark:** browser test, plus the owner's visual check (recorded in the task folder).

**Scenario:**

- Given the phone viewport (390 × 844, touch) and the English home page, when the long answer
  (`long-answer.sse`) is drawn with its sources, its trace link and its contact options (LinkedIn, GitHub, Email),
  then the computed font size of "New conversation" (`#ansNew`) and of each contact option (`#answer .ans-contact a`)
  is at least the largest computed font size of the panel's other secondary text: the trace link's note
  (`#answer .ans-trace`, an `.ans-note`), the first source's top line (`#ansSources .src-top`), its link
  (`#ansSources .src-link`) and the sources heading (`#ansSources h4`), all 12 px.
- Given the same answer on the phone, the panel still stays inside its box and above the question box (F05-T10's
  test, unchanged, still passes with the larger restart link in the header).
- Given a 1440 × 900 desktop, nothing changes: the phone rule doesn't apply there (no assertion; the desktop sizes
  stay `calc(11 * var(--px))`).
- Given the owner's visual check, when he looks at `answer-end-390-en.png` and `answer-end-390-pt.png`, then he
  finds "New conversation" / "Nova conversa" and the contact options readable and sized like the notes and the
  sources' links.

**Planned test:** Playwright, `tests/e2e/answer-layout.spec.ts`, a phone-only test (its own `test.describe` with the
`phone` entry of `VIEWPORTS`, outside the loop), "at 390 px the contact options and the restart link are as large as
the panel's other secondary text": `askLong(page)`, then a helper reading
`parseFloat(getComputedStyle(el).fontSize)` for each locator above; the reference is the largest of the four
secondary texts, and `#ansNew` and each of the three `.ans-contact a` are `toBeGreaterThanOrEqual` it. On
`origin/main` it fails: 3.35 px against 12 px.

### AC2

**Mark:** owner's visual check (screenshots in this folder).

**Scenario:** Given the browser tests' build with the brain running (SwiftShader), the English page and `answer.sse`
drawn (the steps panel still open in its top-right corner), when the owner looks at the screenshots below, then in
each one the card's text reads cleanly and nothing under the card (the steps panel's lines, the answer panel's text,
the brain's labels) reads through it; and away from the panels the card still looks like the site's HUD (its
border, corner marks and tint), not a flat box he dislikes. Screenshots, each named in `visual-check.md` with what
to look at and his verdict:

- `card-over-steps-1440.png`: 1440 × 900, chunk 2's card ("FAQ › Cloud", "Cited in this answer as [1]") open over
  the steps panel, the case of F05-T10's `brain-card-desktop.png` (the "before", linked from `visual-check.md`).
- `card-over-steps-1280.png`: 1280 × 720, a chunk card over the steps panel (less room right of the answer panel,
  so the most overlap).
- `card-over-brain-1440.png`: 1440 × 900, a chunk card open clear of the steps panel, over the brain.
- `hub-card-1440.png`: 1440 × 900, no answer, a hub's card on hover (the fill changes for hub cards too).
- `card-over-answer-390.png`: 390 × 844, the answer open and a tapped chunk's card opening over part of the
  answer panel (the phone's case, which the same fill fixes).

A shot "over the steps panel" is taken only once the card's box intersects `#telemetry`'s box (read with
`boundingBox()`); which chunk and how many drags get it there is the implementer's call.

**How they are captured.** No repository tool covers it: `tools/capture_figures.mjs` captures the blog's figures
(the home page, the brain alone, and the answer panel with reduced motion, so with no brain and no card) and stays
unchanged. The implementer writes a throwaway Playwright script in the session's scratchpad (never committed: a
task folder holds no code), run against the browser tests' build (`npm run build:test`, then
`python3 tools/serve.py 4174 --root dist-test`), which routes the stream and the outside calls as
`tests/e2e/fixtures.ts` and `tests/e2e/outside.mjs` do, opens the page with `?debug` (for `window.__brain`; the
`.dbg` line hidden by an injected style), with motion allowed so the brain starts, and opens a card the way
`brain-answer.spec.ts`'s `tapChunk` does (turn the brain until the point faces the viewer, freeze the clock, tap
it). The AC1 shots come from the same script: 390 × 844 at device scale 2, `long-answer.sse`, the body scrolled to
its end so the header's restart link and the contact options show together, on `/` and on `/pt/`. One heavy run at
a time on the machine.

### Contract

The contract doesn't change.

### Contract verification

None.

### Decisions

1. **The phone size of the two texts: 12 px**, the size the phone block gives the panel's other secondary text
   (`.ans-note`, `.src-top`, `.src-link`, `.ans-sources h4`); at 390 px wide that is 12 px against 3.35 px today.
   The two selectors join the existing `.ans-note, .src-top { font-size: 12px; }` line of the phone block, so the
   secondary size is one rule: `.ans-note, .src-top, .ans-contact, .answer header .ans-restart { font-size: 12px; }`.
   `.answer header .ans-restart` there has the same specificity as its base rule and comes later, so it wins; it
   also stays above `.answer header button`'s 18 px, as today. Alternatives, one line each:
   - 13 px (the body text's `.src-text`): the restart link and the contact options are secondary, and the AC
     compares them to the secondary text, not to the body.
   - `max(12px, calc(11 * var(--px)))` outside the media block: a second way of sizing the same tier; the phone block
     is where every other answer text gets its phone size.
2. **The header on a phone: the question clamps sooner, accepted.** At 12 px "New conversation" is about 115 px
   wide, so the question beside it gets about 190 px instead of about 300 px and its two-line clamp (F05-T10) cuts a
   long question earlier. The whole question stays in the header's `title`, the clamp is the designed behavior, and
   the restart link keeps `white-space: nowrap`; nothing else in the header changes.
3. **The card fix: a near-opaque fill, the same tint.** `.card`'s background becomes
   `linear-gradient(160deg, rgba(24, 34, 55, .92), rgba(10, 15, 28, .95))`: the colors the card shows today over the
   stage's dark background (its current fill composited over `#05080F`: .55 × (40, 56, 88) + .45 × (5, 8, 15) at the
   top, .7 × (12, 18, 34) + .3 × (5, 8, 15) at the bottom), now letting through 8 % to 5 % of what is under it
   instead of 45 % to 30 %, which the 8 px blur, the border and the corner marks (all kept) leave as a faint glow, not
   text. It applies to every card (hub and chunk, desktop and phone, with or without an answer): the steps panel also
   shows while a question streams, and on a phone the card covers the answer panel (the LLD's rule), so a fill
   scoped to `.has-answer` or to desktop would leave the same problem elsewhere and make one card look two ways. The
   `z-index` 7 line's comment becomes: above the answer panel and the steps panel, which it may cover (the answer
   panel on a phone, the steps panel on desktop), so its fill is near-opaque (F05-T18). Alternatives, one line each:
   - **Keep the card clear of the steps panel's box** (`hubs.js` `place()` reading `#telemetry`'s box as it reads the
     answer panel's): both boxes move every frame (the card with its point, the steps panel's left edge with its
     anchors), so avoiding one with the other brings back the frame-to-frame jumps `cardSide` was fixed once to stop;
     at 1280 × 720 the strip right of the answer panel can't always hold both, so it still needs an overlap fallback
     (and then this fill); it doesn't help the phone, where the card covers the answer panel; and it changes the
     LLD's placement rule, so the task would stop being small.
   - **The steps panel above the card, or hidden while a card is open:** the first hides the card the visitor just
     opened; the second hides the steps the visitor is reading, a behavior change the task doesn't ask for.
   - **A fully opaque fill (alpha 1) and no blur:** the card loses the last of its glass for a difference under 8 %
     that the blur already erases; kept as the fallback if the owner's check still sees text through it.
4. **The owner's visual check settles the look.** The fill's values are this plan's; if the owner finds the card
   too heavy or still see-through, that is an escalation, not an implementer's tweak.
5. **Out of scope, as seen while planning:**
   - Wide-short screens (`max-height: 520px` outside the phone block, a landscape phone): the two texts stay
     `calc(11 * var(--px))` there, the same as every other answer text, so the AC's "as the panel's other secondary
     text" holds; their size there is a separate question.
   - The restart link's tap target on a phone (12 px text, no padding) is small; not in the AC.
6. **No build test:** the build tests don't read style values, and the change is CSS only.
7. **No library to weigh:** the task is two style rules and a test.
8. **Left to the implementer:** the test helper's name and shape, within the assertions above; the capture script's
   shape and which chunks and drags give each shot, within the screenshots listed in AC2.

### Files and interfaces

- `src/styles/styles.css` (zorzo-site): the phone block's `.ans-note, .src-top` line gains `.ans-contact` and
  `.answer header .ans-restart` (decision 1); `.card`'s `background` and its comment (decision 3).
- `tests/e2e/answer-layout.spec.ts` (zorzo-site): the AC1 test.
- `docs/features/05-site-in-production/tasks/18-answer-panel-visual-fixes/visual-check.md` and the seven screenshots
  of AC1 and AC2 (zorzo-api): the owner's check, in the task PR.

### Existing tests that change

None. `answer-layout.spec.ts`'s layout test, `brain-answer.spec.ts` and the tests that read `.ans-contact` or `#card`
read text, counts, links and boxes, not sizes or fills.

### Data change

None.

### Documents updated

None: zorzo-site's `docs/lld.md` "Answer panel" and "Chunk card" stay true (see "Size"), and the HLD records no
styles.
