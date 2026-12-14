# Plan for F05-T10: Fixes from the local end-to-end test

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The code lands in two pull requests that each name F05-T10: zorzo-site (items 1, 2 and 3, the home page's half
of item 4 and the sources list's half of item 5) and zorzo-api (the dashboard's halves of items 4 and 5, item 6,
the records and the Status). The zorzo-site browser tests run against the fixture build (`npm test`; spec
"Testing decisions", seam 1) at 1440 × 900 unless a viewport is named; "phone" is 390 × 844 with touch. The
dashboard's page tests use Django's test client (`apps/dashboard/AGENTS.md`).

## Criteria

### AC1

**Mark:** Playwright test

**Scenario:** Given the stream of a long answer (a new hand-written `long-answer.sse`: five claims, about 350
words, citing four chunks of the fixture corpus), when the visitor asks on the home page, on desktop and on a
phone, then, once the checked answer is drawn:
- the panel's box ends above the question box and above the notice and examples under it (`#askBelow`), and
  inside the viewport;
- the panel's body (`.ans-body`, the text, notes, sources, contact options and trace link) scrolls: its content
  is taller than its box;
- after the body is scrolled to its end, the header (the question, "New conversation" and ×) has not moved and
  the trace link is in view.

**Planned test:** Playwright, `tests/e2e/answer-layout.spec.ts`, "a long answer stays inside the panel"
(desktop and phone).

### AC2

**Mark:** Playwright test

**Scenario:** Given the same long answer, when it is drawn, then the sources list (`#ansSources`) is as tall as
its items (not 0), and, when the visitor clicks the last citation mark (`[4]`) in the text, its source opens
(`is-open`, whole passage) and is in view inside the panel's body (`toBeInViewport`, which counts the body's
clipping); the same on a phone.

**Planned test:** Playwright, `tests/e2e/answer-layout.spec.ts`, "a citation shows its source in view".

### AC3

**Mark:** Playwright test

**Scenario:** Given the brain running (SwiftShader) and the page opened with `?debug`, when the visitor asks and
`answer.sse` is drawn (claims citing chunk 2 as [1] and chunk 1 as [2], a removed claim citing chunk 6;
retrieval hits 2, 1, 3, 5), then:
- the brain holds lit exactly chunks 1 and 2 as cited and chunks 3 and 5 as retrieved but not cited; cited
  points have the cited look (amber, full glow) and retrieved ones the softer look; no other chunk is held;
- tapping chunk 2's point (page clock paused, as `openStillCard` does) opens the card with its title and
  heading ("FAQ › Cloud"), its excerpt, and "Cited in this answer as [1]"; tapping chunk 3's shows "Found for
  this question, not cited in the answer"; tapping chunk 6's or 4's shows "Not part of this answer";
- after each tap the held set is unchanged (the tap's wave lights its neighbors only while it passes);
- the Portuguese page shows the same three lines in Portuguese;
- after the panel is closed, nothing is held, and a tapped chunk's card shows its title and excerpt with no
  relation line.

The look itself is checked by the owner in this folder's screenshots (AC3's human half, below).

**Planned test:** Playwright, `tests/e2e/brain-answer.spec.ts`, "the brain lights the answer's chunks and a tap
says how each relates", and "with no answer, a tapped chunk shows what it is". Screenshots
`brain-cited-desktop.png`, `brain-card-desktop.png`, `brain-cited-phone.png` in this folder.

### AC4

**Mark:** Playwright test (site); page test (dashboard)

**Scenario:**
- Given `/` and `/pt/`, on desktop, on a phone and with JavaScript off, then a visible link reads "dashboard"
  (`/`) or "painel" (`/pt/`) and points to `/dash/?lang=en` or `/dash/?lang=pt`.
- Given each dashboard page (`/dash/`, `/dash/evals`, `/dash/defenses`, `/dash/sources`, a trace `/dash/t/<id>`,
  and the notice page of an unknown trace), with `lang` `en`, `pt`, missing and invalid, then the brand
  "zorzo.dev.br" in the top bar is a link to `/?lang=en` (English) or `/pt/` (Portuguese), and the notice
  page's own link points to the same address.

**Planned test:** Playwright, `tests/e2e/home.spec.ts`, "the home page links to the dashboard in its language";
pytest, `tests/dashboard/test_home_link.py`, "every page's brand links home in its language".

### AC5

**Mark:** Playwright test (site); page test (dashboard)

**Scenario:**
- Given the fixture corpus served with chunks 1 to 3's `source_url` set to
  `https://zorzo.dev.br/blog/x/?a=1#h`, `https://zorzo.dev.br.evil.example/x` and
  `https://zorzo.dev.br//evil.example/x`, when their passages show in the sources list (`passages.sse`), then the
  first link's `href` and text are `<the page's origin>/blog/x/?a=1#h`, and the other two are unchanged; with
  the fixture as it is, the FAQ's link is `<origin>/dash/sources#faq-en`; a tool source's GitHub link
  (`tools.sse`) is unchanged.
- Given documents whose `source_url` is `https://zorzo.dev.br/blog/x/`, `HTTP://ZORZO.DEV.BR/?lang=pt#faq`,
  `https://zorzo.dev.br:8443/x`, `https://zorzo.dev.br/\evil.example`, `https://github.com/andrezorzo` and
  `javascript:alert(1)`, then `/dash/sources` links their titles to `/blog/x/`, `/?lang=pt#faq`, the third,
  fourth and fifth as written, and the last not at all; a trace whose cited tool source's `url` is a page of
  zorzo.dev.br links it by its path.

**Planned test:** Playwright, `tests/e2e/ask.spec.ts`, "a source on the site's own domain opens on this
origin"; pytest, `tests/dashboard/test_sources_page.py`, "a link to the site's own pages keeps only its path",
and `tests/dashboard/test_trace_page.py` (the tool sources' case), "a tool source on the site opens by its
path".

### AC6

**Mark:** unit test; document

**Scenario:**
- Given the fake provider answering a schema-bound call with Groq's 400 body (`code` `json_validate_failed`,
  `type` `invalid_request_error`, a `message` and a `failed_generation` that both quote the question), when the
  gateway calls it as the tool step's call, then the call fails over to the next entry, and the
  `model_call_failed` line says `stage=route`, `call=tools`, the entry's provider and model, `error=http 400`
  and `code=json_validate_failed`, and neither the log, the error's text nor its traceback holds the question;
  a body whose `code` is a number or a sentence logs no `code` (`type` instead when it qualifies).
- Given the cause the diagnosis below finds, then the fix's own test passes (by branch: the request as sent
  carries the new cap, or the schema's new shape, or the models file's new order), and this folder's
  `tool-step-400.md` records both local runs over the owner's questions: the 400s and their codes per entry
  before the fix, none for that cause after, and the tool step's fallbacks in each.

**Planned test:** pytest, `tests/core/test_litellm_models.py`, "a provider's error code is kept and its
message isn't"; `tests/core/test_gateway.py`, "a failed call's line names its call, entry and code"; the
branch's test (see Decisions, item 6). Record `tool-step-400.md`.

## Contract

The contract doesn't change: no route, event or table. The `model_call_failed` log line gains fields (LLD
"Logs"); log lines aren't part of the contract.

## Contract verification

None (no contract item).

## Decisions

### 1 and 2. The answer panel scrolls as one body under a fixed header

- **Markup:** the panel keeps its header, and everything under it moves into one body,
  `<div class="ans-body" id="ansBody">`, holding `#ansText` and `#ansSources`. Every note, list and link the
  script adds already goes before or after those two, so it lands in the body; the one exception, the trace
  link (`ans.append`), is appended to the body instead.
- **CSS** (all Baseline widely available): `.answer` stays a flex column with its `max-height` on desktop and its
  `top`/`bottom` on a phone; the header is `flex: none`; `.ans-body` is `flex: 1 1 auto; min-height: 0;
  overflow-y: auto; overscroll-behavior: contain` with the thin scrollbar `.ans-sources` has today;
  `.ans-sources` loses its own `overflow-y`, so it is as tall as its items. The panel can no longer grow past its
  box, so it never reaches the question box (AC1), and the list never collapses (AC2). `scrollbar-gutter` is
  Baseline 2024, not widely available, and isn't used: the scrollbar is thin, and the text's width doesn't
  depend on it enough to matter.
- **The question in the header** is clamped to two lines (`-webkit-line-clamp`, as `.src-text` does), so a
  500-character question can't push the body off; the whole question stays in the box below and goes in the
  header's `title`.
- **Scroll position:** opening the panel for a new question and drawing the checked answer each set the body's
  `scrollTop` to 0, so an answer starts at its top. While the draft streams, the body doesn't follow its end:
  the visitor reads from the top, and the draft is replaced at the end anyway.
- **A citation** (`openSource`) keeps `scrollIntoView({block: "nearest"})`, which now scrolls the body; the
  item opens before it scrolls, so its whole passage is what comes into view. Clicking a mark moves the body
  away from the mark: one scroll area (owner's decision below) accepts that.
- **Hover lines** from a source to its chunk (`placeCite`) read the item's box each frame, so they follow the
  scroll; a source scrolled out of the body's box draws no line (its line is cleared when its box no longer
  intersects the body's).
- **Draft, failures and replies with no answer** use the same body; nothing else changes in what each reply
  shows (zorzo-api LLD "Front against the API").

### 3. What the brain lights and what a chunk's tap shows

Visual direction (frontend-design): the brain already says "amber = now" and the citation marks and citation
lines are amber, so a cited chunk is amber; everything else stays quiet. Two cues per state, so it reads
without color too.

- **States of a chunk point after a reply:**
  - **cited**: a chunk a published claim cites (a claim whose verdict isn't `unsupported`, from the claims'
    `sources`): held at full glow (today's `glow` 2) and tinted amber (`--amber`, `#F5D58A`), so it matches the
    citation marks;
  - **retrieved, not cited**: a retrieval hit with a brain point that isn't cited (in an abstention or a
    search-only reply, every hit): held at a soft glow (larger and brighter than at rest, clearly below cited),
    in its own region color;
  - **everything else**: at rest. A chunk only a removed claim cites is not cited.
- **The wave never holds.** `impulse` lights its start and neighbors as it passes (the flash and the axon
  trail fade as today) and no longer adds them to the held set, and no longer clears it: only `hold` sets
  what stays lit. So a token's landing, a source's click and a tap on any point leave the answer's lit set as
  it was. Without an answer, a tap's wave fades the same way (today it stayed lit until the next tap).
- **Who decides:** `ask.js` computes the reply's chunks once, when it draws the reply: `cited` (chunk id →
  citation number, from `showClaims`' order) and `retrieved` (the hits with a brain point, minus the cited),
  and calls `scene.hold({cited, retrieved})`, which replaces the held set. A cached answer has no retrieval: its
  cited chunks are held, nothing as retrieved. A failure (`showFailure`) holds nothing; a block, a decline, the
  contact reply and `no_context` hold what they found (usually nothing). The wave on the answer's arrival
  starts from the first cited chunk, else the first retrieved.
- **Multi-turn and interruptions:** a new question, closing the panel and "New conversation" clear the held set
  and the reply's chunks at once (`reset`), so a tap between asking and the new reply has no relation line; an
  aborted stream never sets them (its `signal` is checked before drawing, as today); a brain that fails while
  holding stops as today, and the panel is untouched.
- **Hover** still brightens the point under the pointer and, on leaving it, puts it back to its own state
  (cited, retrieved or rest), not to rest.
- **Chunk card.** A tap (a click or a touch tap: `pick` already returns chunks) on a chunk's point opens the card
  (`#card`, the one the hubs use) with: the chunk's title and last heading, as its source item writes them (`FAQ ›
  Cloud`); its text, cut at the last space before `CARD_EXCERPT_CHARS` (160) characters with "…"; with a reply on
  screen, one line saying how it relates (cited with its number, retrieved but not cited, or not part of this
  answer); and, when its `source_url` is a web link, a link to it under the own-site rule (item 5), in a new tab.
  Every reply but a failure counts as a reply on screen (a block or a decline too, whose taps read "not part of
  this answer"); with none, or a failure, no relation line. A chunk the page's corpus doesn't have can't be tapped
  (it has no point). Text goes in with `textContent`, as everywhere.
  - Hover over a chunk doesn't open the card (only a tap): hundreds of points under a moving pointer would
    flicker cards; the hubs keep opening on hover.
  - It closes on a tap on empty space (new, for hub cards too: on a touch screen a card had no way to close
    but another hub), on a tap on another point (which replaces it), when the pointer leaves the point-to-card
    corridor on a hover device (the hubs' rule), when the reply's chunks change (a new question, the panel
    closed), and when the brain fails.
  - Placement follows the hub card's rules (side chosen once on opening, clamped to the stage); on desktop with
    the answer open, its left edge stays right of the panel; the card draws above the answer panel, so on a
    phone it may cover the panel until it is closed.
  - `startAsk` returns `{ relation(index), onChange(fn) }` and `main.js` starts the hubs after it, passing them:
    the interface wires interface modules; the scene still imports neither.
- **Without the brain** nothing here runs: no hold, no card; the panel works the same (zorzo-site LLD "Without
  3D").
- **Test seam:** with `?debug` (the existing switch of the fps line), the scene sets `window.__brain`, read-only:
  `held()` → `{cited: [chunk ids], retrieved: [chunk ids]}` and `point(id)` → `{x, y, front, glow, color}` in
  page coordinates. Nothing else reads it. AC3 taps through the real `pick` at those coordinates; a chunk
  facing away is waited for (the sway brings it round) before the clock is paused, which is the implementer's
  to tune.
- **Implementer's decisions:** the soft glow's exact value and the amber mix (the shader mixes hot points toward
  white, so the cited tint may need a smaller white mix to read amber), checked in the screenshots; whether the
  tint is the color attribute updated on `hold`/`clearHeld` (chunk range only, base colors kept) or a per-point
  state attribute read by the shader; either keeps one draw call and updates on events only (zorzo-site LLD
  "Brain data", budget).

### 4. The site and the dashboard link to each other

- **Home → dashboard:** a link "dashboard" (`/`) or "painel" (`/pt/`, the dashboard's own word in Portuguese),
  `href="/dash/?lang=<en|pt>"`, in the top-right corner beside the PT · EN switch, in the same quiet style, on
  the home page only (blog pages keep their bar). Static HTML in `HomePage.astro`, from `src/i18n/*.json`, so it
  works without JavaScript and without the brain; it stays in view while an answer is open.
- **Dashboard → home:** the brand's text "zorzo.dev.br" in `base.html` becomes a link to `/?lang=en` (English) or
  `/pt/` (Portuguese); the dot and "dashboard" stay text. `/?lang=en` and not `/`: the root's script would send
  a visitor with a saved Portuguese choice to `/pt/` while they read the dashboard in English; `/pt/` and not
  `/?lang=pt`: no redirect hop, and it works without JavaScript. The notice page's "Ask a question" link
  (`/?lang=pt` today) takes the same address. One value, `home_url`, computed from the page's language (a
  context processor or the `render_public` context: the implementer's choice), feeds both.
- Out of scope: the admin (owner only) and the public process's plain-text 404, which is not a page.

### 5. Links to the site's own pages open on the serving origin

The rule is in zorzo-api's LLD, section 5 "Published data", "Links to the site's own pages". How each side
keeps it:

- **Site:** one helper, `siteLink(url)` in `src/scripts/util.js`, used by `appendLink` (chunk and tool sources)
  and the chunk card: `null` unless the scheme is `http` or `https`; parsed with `new URL`; when its `host` (which
  includes a port other than the scheme's default) equals the host of `SITE` (`src/lib/site.mjs`, imported, so the
  domain is written once) and its `pathname` doesn't start with `//`, the result is `location.origin + pathname +
  search + hash` (built by concatenation, never by resolving a bare path, which `//` would turn into another
  host); otherwise the URL as written. The link's text is the URL it opens. A link that fails to parse gets no
  link.
- **Dashboard:** `web_link` in `pages/format.py` (used by `/dash/sources` and the trace's tool sources) applies
  the same rule with `urlsplit`: a module constant `SITE_HOST = "zorzo.dev.br"`; the host is compared as
  `hostname`, with no port or the scheme's default (a port `urlsplit` can't read keeps the URL as written); an
  empty path counts as `/`, and a path must start with `/` with a second character that is neither `/` nor `\`;
  the result is the path, then `?query` and `#fragment` when present. The server can't know the serving origin
  (behind the edge function, `Host` is the Tunnel's), and a relative link opens on whatever origin serves the
  page. The trace's tool-source cell shows the link as its text, so it shows the path.
- **Not changed:** the stored `source_url`, the stream, the contact options (other hosts and `mailto:`), and the
  blog build's own link checks.

### 6. The tool step's 400s: find the cause, then fix it

What is known: the `route` chain serves `route`, `assess`, `reformulate` and the tool step's call; its first entry
is Groq's gpt-oss-20b; a 400 never cools an entry (it is the request's failure), so every tool step tries it
first; the log line says only `http 400`, not which call or entry; F02-T14's probe and round 1 never measured the
tool step's call (its `eval-matrix.md`, "Open points"). Five 400s over six fallbacks is about one 400 per
fallback, while a schema Groq refuses would also fail the second entry (gpt-oss-120b, same provider, same strict
schema) and show two; and three tool steps went through. That points at the model's output, not the request, and
the leading hypothesis is Groq's `json_validate_failed`: the reply didn't validate, which includes a reply cut by
the stage's `max_tokens` (200), since gpt-oss's reasoning counts toward it and the tool step's prompt carries the
passages. The plan doesn't fix on that guess:

- **Step 1, code (zorzo-api PR, tested with the fakes, no provider call):** `ProviderError` gains `code: str |
  None`. `_provider_error` reads the library error's `code`, else its `type` (the OpenAI SDK parses both from the
  error body, and LiteLLM 1.108.5 passes the body through its mapping: checked in the installed source,
  `llms/openai/openai.py` and `exception_mapping_utils.py`), keeps it only when it matches
  `^[a-z][a-z0-9_]{0,63}$`, and reads nothing else of the body. The message stays `http <status>`. The gateway's
  `_failed` logs `call`, `provider` and `model` (when it has the entry) and `code` (when there is one) on
  `model_call_failed`. Nothing else changes: the fallback reason, the span, the cooldown counting and the trace.
- **Step 2, owner-run diagnosis (free tier only, local, no billable call possible):**
  - A copy of `config/models.yaml` with each stage's paid entry removed, at `var/models.free.yaml` (git-ignored),
    so no call can reach OpenRouter's paid model. The API runs on the host from the PR branch (compose's
    `MODELS_FILE` must be baked into the image), as `apps/api/AGENTS.md` "Run the API locally" says, with
    `MODELS_FILE=var/models.free.yaml` and the keys loaded from `infra/.env` (`set -a; . infra/.env; set +a`),
    its stdout to `var/tool-step-run-a.log`; the site from `npm run serve`. The keys are checked only for being
    set: `for k in GROQ_API_KEY GOOGLE_AI_API_KEY; do [ -n "${!k}" ] && echo "$k set" || echo "$k missing"; done`.
    Nothing prints or logs a key.
  - **Run A:** the owner asks his 15 questions of 2026-12-14 on the local site. The record copies only the
    `model_call_failed` lines' fields (`stage`, `call`, `provider`, `model`, `error`, `code`), which hold no
    question, and each tool span's fallback reason from the local trace pages. Whether the questions themselves
    go in the record is the owner's call; by default they are numbered and named by their trace ids.
  - **Run B**, only when run A's tool-call 400s are `json_validate_failed`: the same questions with the copy's
    `route` `max_tokens` at 400 (twice today's; enough for low reasoning plus the call's JSON is what the run
    checks). If those 400s are gone, the cause is the cap.
- **Step 3, the fix (rules decided now; which branch applies comes from the runs, and the owner confirms it in
  the chat before the config or code changes, since a models-config change is his):**
  - **The cap** (run B clears it): `config/models.yaml`'s `route` `max_tokens` takes run B's value, with a line
    in its comment and a dated note in F02-T14's `eval-matrix.md`; the LLD's models config is updated through the
    `lld` skill if it states the value. Test: the tool step's request as the fake provider receives it carries the
    models file's `route` cap (`tests/core/test_gateway.py`). AC6 reads the cap as part of "the call's shape".
  - **The schema** (a 400 that names the request's schema, the same for every entry of a provider): the shape
    in `_tool_calls_schema` changes to one the provider takes, and a unit test pins it for every menu the zorzo
    domain's intents make (`tests/core/test_tools.py`).
  - **The model** (run B still fails it, or a code that names the model): the `route` chain's order changes so a
    model that answered the tool call in run A comes first, with its reason and run A's numbers in F02-T14's
    `eval-matrix.md` as a departure from round 1's order (the chain also serves `route`, so its round 1 numbers
    weigh in), and the LLD's "Production chains" through the `lld` skill. Test: the models file's test of the
    order.
  - Anything else (a separate tool-step stage or cap, which changes the models config's schema and LLD 6.3)
    becomes a new task.
  - **Run C:** after the fix, the same questions under the same free-only copy (with the fix applied to it), into
    `tool-step-400.md`: no tool-call 400 for that cause.
- **The model config version** changes with any fix in `config/models.yaml`, so the answer cache's entries made
  under the old one aren't reused: expected (LLD "Configuration").

### Library before own code

- **Provider error code:** the OpenAI SDK already parses `code` and `type` from the error body
  (`openai/_exceptions.py`, `APIError.__init__`), and LiteLLM keeps the body on its mapped exceptions; we only
  filter. No library logs that safely for us: LiteLLM's own error lines quote the request (its loggers run at
  `critical`, LLD "Logs").
- **URL rewrite:** the platform's `URL` and Python's `urllib.parse.urlsplit`; no library.
- **Card and scroll:** native CSS and the existing card; no tooltip or scroll library (as F05-T08).

### Decisions taken by the owner

The owner approved every recommendation below on 2026-12-14; the alternatives stay as the record.

- **Decided: how the answer panel scrolls.** Taken: one scroll body under a fixed header, the same on desktop
  and a phone (above). Alternatives: (b) the text scrolls and the sources keep a fixed share below it (marks and
  their source in view together, but two small scroll areas, cramped on a phone); (c) the panel grows to the
  screen and the page scrolls (simplest, but the panel then covers the question box, which is item 1).
- **Decided: what the brain lights and how.** Taken: cited chunks amber at full glow, retrieved but uncited
  ones a soft glow in their region color, the wave never held, a tap opens the chunk card with its relation
  (above). Alternatives: (b) light only the cited chunks (cleanest, but abstentions and search-only replies, which
  cite nothing, would light nothing though they show passages); (c) keep the wave's neighbors lit, dimmer (more
  "brain-like", but a lit point would no longer mean "part of this answer", which is AC3's rule).
- **Decided: where the two links go.** Taken: the home page's link beside the language switch (top right,
  every viewport, also while an answer is open); the dashboard's brand as the link back, `/?lang=en` or `/pt/`.
  Alternatives: (b) the link in the hero's section navigation at the bottom (it hides while an answer is open,
  and that list is the page's own sections); (c) a brain hub "dashboard" (a new point and card, `brain.json`
  re-placed, and nothing without 3D); (d) on the dashboard, an extra "site" link in the top bar besides the
  brand (more visible, one more item in a full bar).
- **Decided: own-site links.** Taken: path, query and fragment kept on the serving origin, exact host only,
  the `//` guard (above). Alternatives: (b) also `www.zorzo.dev.br` and subdomains (none is served today); (c)
  rewrite at ingest (one place, but the stored data would stop naming the live page, which the blog build and
  `list_projects` read).
- **Decided: the tool step's 400.** Taken: log the provider's error code first, diagnose with owner-run local
  runs on a free-only models file, then fix by the branch the runs show (above), leading hypothesis the 200-token
  cap. Alternatives: (b) move gpt-oss-20b down the `route` chain now (no diagnosis, but it also changes `route`,
  whose round 1 numbers put it first, and may hide a cap problem the next model hits too); (c) raise the cap now
  (likely right, but unproven, and AC6 asks for the cause found).

## Files and interfaces

zorzo-site:

- `src/components/HomePage.astro`: `.ans-body` wrapping `#ansText` and `#ansSources`; the dashboard link beside
  `LangSwitch` (a corner wrapper holding both); `title` on `#ansQ` set by the script.
- `src/i18n/en.json`, `pt.json`: `hero.dashboard` ("dashboard", "painel").
- `src/styles/styles.css`: `.answer`'s header and body, `.ans-body`, `.ans-sources` without its own scroll,
  `.ans-q` clamp, the corner row and its link, the chunk card's relation line, `.card` above the panel.
- `src/scripts/ui/ask.js`: `startAsk(...)` returns `{ relation(index), onChange(fn) }`; the reply's chunks
  computed when it is drawn; `scene.hold({cited, retrieved})`; body scroll resets; the trace link into the body;
  `appendLink` through `siteLink`.
- `src/scripts/ui/hubs.js`: `startHubs(scene, stage, { chunks, relation, onChange })`; the card for a hub or a
  chunk; closing on an empty tap.
- `src/scripts/scene/scene.js`: `impulse(start, depth)` (no `keep`, never holds or clears); `hold({cited,
  retrieved})` replacing the held set with two looks; hover restores a point's own state; `window.__brain` under
  `?debug`.
- `src/scripts/main.js`: starts the hubs after `startAsk`, passing its relation.
- `src/scripts/i18n.js`: the relation lines and the card's link label, in both languages.
- `src/scripts/util.js`: `siteLink(url)`.
- `tests/fixtures/streams/long-answer.sse` (new, hand-written, fixture ids); `tests/e2e/fixtures.ts` (its name);
  `tests/e2e/answer-layout.spec.ts` and `brain-answer.spec.ts` (new); `home.spec.ts` and `ask.spec.ts` (cases).
- `docs/lld.md`: section 2 "Modules" ("Answer panel": the body and its scroll; `hubs.js` and `ask.js` lines;
  the debug seam), section 3 "Brain data" ("Effects": the two held looks, the wave that never holds, the chunk
  card), with the code.

zorzo-api:

- `apps/dashboard/pages/templates/pages/base.html`: the brand's link; `notice.html`: the same address.
- `apps/dashboard/pages/` (`http.py` or a context processor): `home_url`.
- `apps/dashboard/pages/format.py`: `SITE_HOST`; `web_link` with the own-site rule.
- `apps/dashboard/pages/static/pages/styles.css`: the brand link's style.
- `packages/core/src/rag_core/ports/…` (`ProviderError`): `code`.
- `packages/core/src/rag_core/adapters/litellm_models.py`: `_provider_error` keeps the code.
- `packages/core/src/rag_core/services/gateway.py`: `_failed` logs `call`, `provider`, `model`, `code`.
- `tests/fakes/openrouter.py`: a behavior answering Groq's 400 body.
- `tests/core/test_litellm_models.py`, `tests/core/test_gateway.py`, `tests/dashboard/test_home_link.py` (new),
  `tests/dashboard/test_sources_page.py`, `tests/dashboard/test_trace_page.py`.
- Step 3's branch: `config/models.yaml` and its test, or `packages/core/src/rag_core/services/tool_loop.py` and
  `tests/core/test_tools.py`; F02-T14's `eval-matrix.md` for a config change.
- `docs/features/05-site-in-production/tasks/10-local-end-to-end-fixes/tool-step-400.md` (runs A, B, C) and the
  screenshots.

## Existing tests that change

- zorzo-site `tests/e2e/ask.spec.ts` ("shows the passages of a search-only answer") and `answer.spec.ts` ("a
  citation opens its passage"): the FAQ's link was `https://zorzo.dev.br/dash/sources#faq-en`; it is now the test
  server's origin with that path (item 5).
- zorzo-site `tests/e2e/streams.spec.ts`: the list of stream files gains `long-answer.sse`.
- Any zorzo-site test that relied on a tap's wave staying lit, or on `impulse`'s `keep`: none found; the
  implementer checks the suite.
- zorzo-api: none (no dashboard test reads the brand; the gateway's and adapter's tests gain cases, none changes).

## Data change

None. (A models-config change in step 3 is configuration, recorded as above.)

## Documents updated

- zorzo-api `docs/lld.md`, section 3 "Logs": the `model_call_failed` line's fields and the provider's error code
  rule.
- zorzo-api `docs/lld.md`, section 5 "Published data": "Links to the site's own pages", the new rule.
- zorzo-api `docs/lld.md`, section 8 "Front against the API": the `claim` row's links point to that rule;
  "Interface language", the home page's dashboard link.
- zorzo-api `docs/lld.md`, section 8 "Dashboard pages": the `/dash/sources` row and "Tool calls on the trace"
  point to that rule; "Language", the brand's home link and the notice page's.
- zorzo-site `docs/lld.md`, sections 2 and 3: with the code, in the zorzo-site PR (spec "The site", Documents).
- At step 3, if the fix changes a value or a chain the LLD states: `docs/lld.md` through the `lld` skill, and
  F02-T14's `eval-matrix.md`, in the task PR.
