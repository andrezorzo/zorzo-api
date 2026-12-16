# F05-T12: the owner's decisions during implementation

- **answer-panel, Portuguese** (2026-12-15): the capture uses `tests/fixtures/streams/answer.sse` in both
  languages, so the Portuguese figure shows the Portuguese interface around the fixture's English answer. Accepted;
  the Portuguese caption says the answer is an example in English (option B of: a Portuguese copy of the stream,
  accept the mix, or no Portuguese figure).
- **Hero text over the cover** (2026-12-15): with a cover, on a wide screen, the hero text starts at the page's
  gutter (aligned with the logo), over the cover's empty dark third, not at the text column of the F05-T11 grid,
  which put the title over the cover's screen (option A of: text at the gutter, art anchored right, or a darker
  scrim only).
- **Animation start** (2026-12-15): every animation of "The path of a question" begins `indefinite` and
  `figure-motion.js` starts them together, each with its own offset, instead of chaining from the first: Chromium
  reads a hyphenated id in `<id>.begin` as an offset, so the chain never ran. Same behaviour on screen. Accepted.
- **Lazy-loading test margin** (2026-12-15): "no figure below the fold requested before the scroll" counts only
  figures more than 3,000 px below the window, Chromium's widest lazy-load distance. Accepted.
- **"Sonda"** (2026-12-15): the shared round-run diagram keeps "Sonda" in Portuguese, the word evals-model-rounds
  uses.
- **Only script-started animations** (2026-12-15, code-review finding): the SVG check accepts only
  `begin="indefinite"` and refuses a syncbase begin (`<id>.begin`/`.end` with an offset), which the plan allowed:
  with every animation started together by `figure-motion.js` and every id hyphenated, a chained animation would play
  out of order (option A of: refuse chained begins, or start only the unchained ones).
- **SVG check with a real parser** (2026-12-15, security and code-review findings): the regex scan kept disagreeing
  with the browser's HTML parser (breakout tags, comments, whitespace, end tags). The build now parses each figure SVG
  with parse5 (the spec HTML parser, already installed through Astro, now a direct dependency at 8.1.1), keeps only
  the elements and attributes `tools/draw_figures.mjs` writes, refuses anything else (CSS animation in `style`
  included), and inlines parse5's own serialization of the checked tree (option A of: parse5, or an allow-list on
  the regex scan).
