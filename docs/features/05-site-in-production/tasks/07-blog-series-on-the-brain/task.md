# 07: Blog series on the brain

**Status:** in progress

**What to build:** A visitor can open a page for each blog series, listing its posts in order, in English and
in Portuguese, and reach two of those series straight from the brain: new points on its back, where no point
is lit today, each opening a card that leads to the series page. The "Blog" point stays the main way into the
blog, and the brain stays readable on a phone.

**Decisions owned:**
- The series page's path and how the build makes one page per series from the posts' `series` field.
- Where the new points sit on the brain, and how their labels avoid each other and the existing ones.

**Blocked by:** 06 (Home page below the brain): both change the brain's cards.

- [ ] **AC1** · The build makes one page per series, in English and in Portuguese, for the four series the
  corpus holds today (How this was built, How the site is evaluated, Understanding the code, Reading the
  dashboard): the series name and its posts in part order, each linking to its post; a new series in the
  corpus gets its page without code changes.
- [ ] **AC2** · The blog index and each post's series line link to the series page.
- [ ] **AC3** · The brain has two new points, on its back, for "How this was built" and "How the site is
  evaluated"; each opens a card titled "Blog · <series>", with one line about the series and a link to the
  series page in the page's language.
- [ ] **AC4** · The "Blog" point and its card stay as they are, leading to the blog index.
- [ ] **AC5** · At 390 px wide and on desktop, no point label overlaps another, and without WebGL the hub
  list shows the two series links too.
- [ ] **AC6** · The browser suite passes, and screenshots of the two new cards and of one series page in each
  language are in this folder for the owner's review.
