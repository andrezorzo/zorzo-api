# 10: Fixes from the local end-to-end test

**Status:** to do

**What to build:** What the owner found when he ran the whole system locally with the production models
(2026-12-14), fixed before the domain is delegated. Each item is what the visitor sees go wrong:

1. **A long answer breaks out of its panel.** On the home page, an answer longer than the panel's height runs
   past its bottom edge, over the question box and the privacy note, and pushes the sources list off the screen.
   In `zorzo-site/src/styles/styles.css`, `.answer` is a flex column with a `max-height`, and only
   `.ans-sources` scrolls: `.ans-text` keeps its content's height (`min-height: auto`), so it overflows. The
   browser tests didn't catch it, since their recorded streams hold short answers.

More items join this list while the owner tests, before the plan commit.

**Decisions owned:**
- How the answer panel scrolls (one scroll area for the text and the sources below a fixed header, or another
  layout), on desktop and on a phone.

**Decisions consumed from other tasks:**
- The answer panel's layout and the sources list (F01 and F02's site tasks, the last F02-T37).

**Blocked by:** none.

- [ ] **AC1** · An answer longer than the panel stays inside it: the header stays in view, the text and the sources
  scroll, and nothing covers the question box, on desktop and on a phone (browser test with a long recorded
  answer).
