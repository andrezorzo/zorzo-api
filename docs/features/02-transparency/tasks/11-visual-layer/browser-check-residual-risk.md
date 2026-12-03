# Residual risk: the headless browser check

`tools/browser-check` (owner's decision, 2026-12-02: a manual tool kept in the repo, not run in CI) verifies the
visual layer in headless Chromium and, with `--expected`, the plotted values against an oracle `seed.py`
computes from the rows it inserts. What it can't promise:

- **Real devices.** Touches are synthesized through Chrome DevTools (`Input.dispatchTouchEvent`); a real
  finger (momentum, slop distance) can still behave differently. The owner's manual check covers it.
- **The renderer.** The 3D chart is checked on SwiftShader at 1536 px; the measured tolerances (bar heights
  within 8% or 1 px, the steps' scale ratio 0.85–1.05 per depth step, the front step's bases 2–10 px below
  its floor, the drawn-pixel share above 0.15 near the step colours) come from that renderer and the seed.
  Another viewport, a real GPU or another seed may need them measured again (`CHROMIUM_ARGS` overrides the
  flags).
- **Bars of 1–2 px.** A small step (cache) is checked by a per-bar window and a step-average margin of
  0.7 px, which sits 0.14 px above the average of bars drawn at half their value: a smaller error, or a
  different renderer, can pass. Its floor is placed between its two neighbours, so a wrong depth is caught
  only through the height window.
- **Offsets.** A constant offset on every bar is caught above about 30 ms (the front step's bases); a
  per-step offset on a deeper step is absorbed into its fitted floor, limited only by the floor ordering.
- **Hidden tops.** Up to 5 bars per step whose top may be covered are left out of the height fit.
- **The oracle's scope.** It follows docs/lld.md "Dashboard pages" for the rows the seed writes (an expired
  trace, a hidden trace and an unknown step included); removed traces and unknown outcomes aren't seeded.
- **Seed shape (accepted after the last review round).** The height check places a small step's floor only
  between two adjacent fitted steps. `seed.py` refuses a small step at either end, but not every shape the
  check can't measure: a small step next to the unknown step (one span, never fitted), two adjacent small
  steps, or a step that sits near the 5% threshold (the unknown step's 77 ms is close to 5% of the largest
  daily mean) would make the check FAIL on a correct page, or the seed refuse needlessly. The current seed
  passes; a seed change must keep each small step between two steps with at least 4 days of values.
