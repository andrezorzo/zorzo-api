# 08: Career strip that points to its cards

**Status:** in progress

**What to build:** A visitor who moves over the career strip sees, on each stretch, a pop-up with the company
and its years, and the company's card below lights up; on a phone a tap does the same. Going the other way,
a card under the pointer or the keyboard lights up its stretch, so the cards stay the way in for keyboard and
screen reader users, and the strip stays decorative for screen readers.

**Decisions owned:**
- How a stretch and its card are tied together (markup and the module that links them).
- The pop-up's placement rule, so it never leaves the screen.

**Blocked by:** None (can start immediately).

- [ ] **AC1** · On desktop, hovering a stretch shows a pop-up with the company and its period, in English and
  in Portuguese, and highlights the matching card below; leaving the stretch removes both.
- [ ] **AC2** · On a phone, a tap on a stretch shows the pop-up and the highlight; a tap elsewhere or on
  another stretch closes or switches them.
- [ ] **AC3** · Hovering a card, or focusing it with the keyboard, highlights its stretch on the strip; the
  strip stays hidden from screen readers, and the cards carry the same information.
- [ ] **AC4** · The pop-up never leaves the screen, including the short stretches at both ends (2002 and now)
  at 390 px wide.
- [ ] **AC5** · With `prefers-reduced-motion`, the pop-up and the highlight appear without animation; without
  JavaScript, the strip and the cards stay as they are today.
- [ ] **AC6** · The browser suite passes, and screenshots of a hover on desktop and a tap on a phone, in each
  language, are in this folder for the owner's review.
