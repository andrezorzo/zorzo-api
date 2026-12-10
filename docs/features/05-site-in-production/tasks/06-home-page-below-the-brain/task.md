# 06: Home page below the brain

**Status:** in progress

**What to build:** A visitor who scrolls past the brain finds sections that keep the brain's standard: the
text uses the width of the career strip instead of a narrow column, on a phone too; the hero's navigation
takes them to each section; long content opens and closes in place with an animated transition, so the
page is shorter; and each section comes in with motion as it scrolls into view. Selected work leaves the
page, since the career narrative already tells it; projects lists all of André's projects; and every
hub on the brain and every internal link leads to its place. The font and colors stay as they are.

**Decisions owned:**
- How a section opens and closes (element, animation, how it works without JavaScript and with the keyboard).
- How a section comes in on scroll, and what `prefers-reduced-motion` turns off.
- The content width rule (the career strip's edges as the limit) on desktop and phone.

**Blocked by:** None (can start immediately). The owner delegates `zorzo.dev.br` (F05-T02, owner step 7)
only after this task is merged.

- [ ] **AC1** · On desktop, every section's text reaches the right edge of the career strip, which stays as
  it is; at 390 px wide no section scrolls sideways.
- [ ] **AC2** · The hero's navigation has one link per section, and every internal link on the page (that
  navigation, the brain cards' "See projects" and "Get in touch") lands on its own section, not all on
  `#content`, in English and in Portuguese.
- [ ] **AC3** · The career narrative shows its first paragraph; the rest, about each company, opens and
  closes under a "read more" control.
- [ ] **AC4** · Selected work is gone from the page in both languages, with its texts.
- [ ] **AC5** · Projects lists prosa, zorzo.dev.br (`zorzo-api` and `zorzo-site`), Battle of the Bits
  (botb.run) and ArtesCalc, each with a one-line description, its language and its public link where it has
  one, and each opening and closing like AC3.
- [ ] **AC6** · The FAQ shows one heading, and each question opens and closes its answer.
- [ ] **AC7** · Opening and closing are animated, each section comes in with motion when scrolled into view,
  and with `prefers-reduced-motion` nothing moves; without JavaScript every section and every closed part
  can still be read.
- [ ] **AC8** · The brain's "How this site works" card links to the blog post "How the site works" in the
  page's language, instead of "coming soon".
- [ ] **AC9** · The browser suite passes, and screenshots of the home page on desktop and phone, in English
  and in Portuguese, closed and open, are in this folder for the owner's review.
