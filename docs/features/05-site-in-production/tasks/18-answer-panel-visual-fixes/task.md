# 18: The answer panel reads well on a phone and beside the steps panel

**Status:** to do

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
