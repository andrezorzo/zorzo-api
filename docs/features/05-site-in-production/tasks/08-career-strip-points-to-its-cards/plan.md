# Plan for F05-T08: Career strip that points to its cards

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

## Criteria

Every test below is in zorzo-site, against the fixture build (`npm test`; spec "Testing decisions", seam 1),
in a new `tests/e2e/career.spec.ts`, at 1440 × 900 unless a viewport is named.

### AC1

**Mark:** Playwright test

**Scenario:** Given the home page in English and in Portuguese, when the mouse moves over each of the strip's
five stretches, then a pop-up shows that company and its period as its card writes them (for example
"Alert Logic · 2006 – 2024", "Titan Shark Technology Group · 2025 – presente"), and that card, and only that
one, is highlighted; when the mouse leaves the strip, the pop-up is hidden and no card is highlighted.

**Planned test:** Playwright, "hovering a stretch names its company and lights its card".

### AC2

**Mark:** Playwright test

**Scenario:** Given the home page at 390 × 844 with touch, when the visitor taps the Alert Logic stretch, then
the pop-up and the Alert Logic card's highlight show; when they tap the Aleo stretch, both switch to Aleo; when
they tap outside the strip, both go away.

**Planned test:** Playwright, "a tap on a stretch shows it, another switches, outside closes".

### AC3

**Mark:** Playwright test

**Scenario:** Given the home page, when the mouse moves over a card, then its stretch is highlighted; when a
card gets keyboard focus (Tab), then its stretch is highlighted, and it clears when focus leaves; the strip
keeps `aria-hidden="true"`.

**Planned test:** Playwright, "a card under the pointer or the keyboard lights its stretch".

### AC4

**Mark:** Playwright test

**Scenario:** Given the home page at 390 × 844, when the visitor taps the first stretch (2002) and then the last
one (now), then the pop-up's box lies inside the viewport each time.

**Planned test:** Playwright, "the pop-up stays on screen at both ends".

### AC5

**Mark:** Playwright test

**Scenario:**
- Given `prefers-reduced-motion: reduce`, when a stretch is hovered, then the pop-up and the highlight show with
  no transition (computed `transition-duration` 0s).
- Given JavaScript off, then the strip has no pop-up, no card is focusable that wasn't before, and the strip and
  the cards look as they do today.

**Planned test:** Playwright, "reduced motion shows it without moving" and "without JavaScript the strip is as
before".

### AC6

**Mark:** human review

**Scenario:** Given this folder, when the owner opens the screenshots (a hover on desktop and a tap on a phone,
in English and in Portuguese), then they show the pop-up and the lit card; and the zorzo-site PR's CI shows the
browser suite passing.

## Contract

The contract doesn't change: no route, event or table.

## Contract verification

None (no contract item).

## Decisions

- **One source for the text:** each stretch and its card share a `data-role` key (`titan`, `aleo`, `alert`,
  `instrodi`, `government`). The pop-up's text is read from the card at run time (its name and its period,
  joined by " · "), so no company name or date is written twice and no new i18n key is needed.
- **Hit area by position, not by element:** the short stretches (2002, Aleo, now) are 3–7% of the strip, about
  10–25 px wide on a phone. A pointer anywhere over the strip picks the stretch whose span holds its x, or the
  nearest one when it is in a gap, so every stretch can be hovered and tapped.
- **A module, `src/scripts/ui/career.js`, `initCareer(root)`,** started from `main.js` with the other section
  modules, before the brain:
  - mouse and pen: `pointermove` over the strip shows and moves the pop-up and the highlight, `pointerleave`
    clears them;
  - touch: `pointerdown` on the strip shows the picked stretch (a second tap on the same stretch closes it); a
    `pointerdown` outside the strip closes;
  - cards: `pointerenter`/`pointerleave` and `focusin`/`focusout` light the card's stretch. The module gives each
    card `tabindex="0"`, so keyboard users reach the link from card to strip; without JavaScript the cards stay
    as they are (AC5).
- **The pop-up** is one element inside `.strip` (so it stays out of the accessibility tree with it), placed
  above the stretch's center and clamped to the strip's box, which never leaves the column, so it never leaves
  the screen (AC4). It is hidden by default; without JavaScript it is never shown.
- **Highlight:** an `is-lit` class on the stretch (brighter fill) and on the card (its left border and name in
  amber), with a 150 ms transition; under `prefers-reduced-motion` the transitions are off.
- **No library:** a tooltip library (Floating UI, Tippy) would add a dependency for one clamped element over a
  box that doesn't scroll on its own; the placement is a few lines.
- **No scroll to the card:** on a phone, the five cards stack below the strip, so a tapped stretch's card may be
  off screen. The page doesn't scroll to it: the pop-up already names the company and its period, and moving the
  page under the visitor's finger is worse than a highlight they scroll to (owner, 2026-12-10).

## Files and interfaces

zorzo-site:

- `src/components/HomePage.astro`: `data-role` on each `.seg` and each `.roles li`; the pop-up element in
  `.strip`.
- `src/scripts/ui/career.js` (new): `initCareer(root)`; started from `src/scripts/main.js`.
- `src/styles/styles.css`: the pop-up, `is-lit` on stretches and cards, the reduced-motion rule.
- `docs/lld.md`: section 2 "Modules" (the module, under "Below the hero"), with the code.
- `tests/e2e/career.spec.ts` (new).

## Existing tests that change

None.

## Data change

None.

## Documents updated

- zorzo-site `docs/lld.md` (section 2, "Below the hero"): with the code, in the zorzo-site PR (spec "The site",
  Documents). Nothing in zorzo-api's LLD or HLD describes the strip.
