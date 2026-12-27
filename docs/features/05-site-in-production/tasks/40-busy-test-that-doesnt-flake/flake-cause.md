# Flake cause: the steps panel's close

The record for AC1 of F05-T40: why `#teleClose`'s click failed under load, the fix, and the numbers before and after.

## Symptom

- `busy.spec.ts`, "the steps panel's close stops the question and frees the box", failed now and then under load. F05-T04's full verification on 2026-12-26 had 1 failure in the full run and 2 of 10 runs with `--repeat-each=10`.
- The click on `#teleClose` timed out with "element is not stable".
- `ask.spec.ts`, "a stop cancels the question in flight", clicks the same button and failed the same way.

## Evidence

- **Repro (2026-12-27):** both tests with `--repeat-each=12 --workers=12 --trace=retain-on-failure`. 1 of 12 failed for each.
- **Trace:** the click retried for 24 s, and every try ended "element is not stable".

## Cause

- **The panel moves:** `placeTele` (zorzo-site `src/scripts/ui/ask.js`) moves the steps panel every frame to the screen point of its anchor chunk on the brain.
- **The brain sways:** in the frame loop of `src/scripts/scene/scene.js`, the brain starts its idle sway 2.5 s after the visitor's last input and reaches full sway at 5.5 s.
- **Alone, it passes:** the click lands within 2.5 s of the Enter, while the brain is still.
- **Under load, it fails:** the checks before the click take longer than 2.5 s. The panel then moves on every frame, so Playwright's stability check, which needs the same box on two frames, never passes.

## Fix

- **The clock starts paused:** both tests call `stillClock` before `goto`, the pattern from F05-T38. No frame runs unless the test drives the clock, so the panel holds still for the click.
- **Sending:** the question goes out with `sendQuestion`.
- **Answer drawn:** in `ask.spec.ts`, after the second question's response arrives in real time, the test runs frames until the answer is drawn. It then runs 1 s of page time so a staggered source list would have entered before the check for no sources.
- **What stays the same:** no product change, no retry, no longer timeout, no `waitForTimeout` and no forced click.

## Numbers

| Run | Before | After |
| --- | --- | --- |
| Both tests, `--repeat-each=12 --workers=12` | 1 of 12 failed for each | n/a |
| Both tests, `--repeat-each=20 --workers=12` | n/a | 40 of 40 passed (2026-12-27) |
