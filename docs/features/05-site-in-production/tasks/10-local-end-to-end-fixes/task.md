# 10: Fixes from the local end-to-end test

**Status:** done

**What to build:** What the owner found when he ran the whole system locally with the production models
(2026-12-14), fixed before the domain is delegated. Each item is what the visitor sees go wrong:

1. **A long answer breaks out of its panel.** On the home page, an answer longer than the panel's height runs
   past its bottom edge, over the question box and the privacy note, and pushes the sources list off the screen.
   In `zorzo-site/src/styles/styles.css`, `.answer` is a flex column with a `max-height`, and only
   `.ans-sources` scrolls: `.ans-text` keeps its content's height (`min-height: auto`), so it overflows. The
   browser tests didn't catch it, since their recorded streams hold short answers.

2. **The sources list vanishes, so the citation marks look broken.** An answer whose text nearly fills the panel
   shows `[1]` to `[4]` but no sources list: clicking a mark lights the brain and does nothing else. Same root:
   `.ans-sources` scrolls (`overflow-y: auto`), so its minimum height is 0 and the flex column shrinks it to
   nothing under the text, with the contact links still below it; the opened source scrolls into a list with
   no height.

3. **The brain lights points that have nothing to do with the answer, and a lit point opens nothing.** After an
   answer, the brain holds every retrieved chunk lit (`src/scripts/ui/ask.js`, `scene.hold(ks)`), cited or not,
   and the impulse wave keeps every chunk it reaches lit (`src/scripts/scene/scene.js`, `impulse`: the graph's
   neighbors, two or three steps out). Tapping a chunk's point only replays the wave: a tap opens a card for a
   hub alone (`src/scripts/ui/hubs.js`). A visitor sees many bright points, taps one and gets nothing.

4. **The site and the dashboard don't link to each other.** The home page has no link to the dashboard: a
   visitor reaches `/dash/` only by typing it. On the dashboard, the "zorzo.dev.br" brand in the top bar is plain
   text (`apps/dashboard/pages/templates/pages/base.html`, `.brand`), and no link goes back to the home page;
   only the notice page has one (`notice.html`).

5. **A source's link leaves the local site.** A corpus post's `source_url` is its page on the live domain
   (`https://zorzo.dev.br/blog/<base>/`, `docs/lld.md`, "Blog"), and the sources list (`src/scripts/ui/ask.js`,
   `appendLink`) and `/dash/sources` (`source_cells.html`) link it as written, so a local or preview site sends
   the visitor to production, where the post may not exist yet. The same page is served locally
   (`http://127.0.0.1:4173/blog/<base>/`).

6. **The tool step falls back most of the time.** In the owner's test (15 questions, 2026-12-14), the `tools`
   step fell back in 6 of its 9 spans, against 1 in 15 for `route` and 1 in 10 for `answer`: the API logged five
   `http 400` on the `route` stage, whose chain also serves the tool step's call, and its first entry is Groq's
   gpt-oss-20b. The log keeps only the status, so the reason of the 400 isn't known. Each fallback costs the
   visitor a second call's time and spends the next entry's free quota.

The owner's first round of tests ended here (2026-12-14); a later round's findings go in a new task.

**Decisions owned:**
- How the answer panel scrolls (one scroll area for the text and the sources below a fixed header, or another
  layout), on desktop and on a phone.

- What the brain lights after an answer (the cited chunks, the retrieved but uncited ones, the wave's
  neighbors) and how each looks; what tapping a chunk's point shows (its heading and excerpt, and whether it is
  cited, retrieved but not cited, or not part of the answer).

- Where the home page links to the dashboard (the hub list, the top or the bottom of the stage), and how the
  dashboard links back (the brand, an extra link in the top bar), keeping the language: the dashboard's
  `?lang=pt` returns to `/pt/`, and the Portuguese home page opens `/dash/?lang=pt`.

- How a link to the site's own domain opens on the origin that serves the page (the path alone, kept on the
  current origin), in the sources list and on `/dash/sources`, while links to other hosts stay as written.

- Why the tool step's first call gets a 400 (the provider's error body, read locally without logging the
  question), and the fix: the call's shape, or the tool step's chain order (a models-config change, in the
  record of F02-T14's rounds).

**Decisions consumed from other tasks:**
- The answer panel's layout and the sources list (F01 and F02's site tasks, the last F02-T37).

**Blocked by:** none.

- [x] **AC1** · An answer longer than the panel stays inside it: the header stays in view, the text and the sources
  scroll, and nothing covers the question box, on desktop and on a phone (browser test with a long recorded
  answer).
- [x] **AC2** · With a long answer, the sources list keeps a visible height, and clicking a citation mark shows
  its source in view (browser test).
- [x] **AC3** · After an answer, a lit point is a chunk of that answer, and its look tells a cited chunk from a
  retrieved but uncited one; tapping any chunk's point shows what it is and how it relates to the answer, or
  that it isn't part of it (browser test).
- [x] **AC4** · The home page links to the dashboard and every dashboard page links back to the home page, each
  in the visitor's language (browser test on the site; page test on the dashboard).
- [x] **AC5** · On a local site, a source whose link is a page of zorzo.dev.br opens that page on the local
  origin, in the sources list and on `/dash/sources`; a link to another host is unchanged (browser test; page
  test).
- [x] **AC6** · The tool step's first call no longer fails with a 400 for the cause found, shown by a test of the
  call's shape or by the chain order with its reason recorded (unit test; a local run over the owner's questions,
  recorded in this task folder).
  Cause found (gpt-oss-20b's tool calls, runs A and B); the fix is waived by the owner (2026-12-14), who keeps
  the chain and its fallback as they are: `tool-step-400.md`, "Cause and fix", and `residual-risk.md`.
