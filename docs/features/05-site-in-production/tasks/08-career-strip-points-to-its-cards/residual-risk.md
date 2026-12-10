# Residual risk (F05-T08)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| A pen tap that drags far enough to start a pan ends in `pointercancel`, not `pointerup`, so the distance test runs from the tap point and the pop-up may close as the pen lifts. | The pop-up guesses, from pointer events alone, whether a pen can hover; every round of review found another edge of that guess (six rounds). The page reads the same without the pop-up (the cards carry the company and period), so this gap is accepted rather than patched further (code review, 2026-12-10). | A pen user reporting the pop-up vanishing after a tap. |
| A pen's eraser end touching the screen reports `buttons` 32 with bit 0 off, so the code reads it as not touching, and an eraser tap that slides off the strip closes the pop-up. | Same heuristic as above; the eraser end on a career strip is a rare input (code review, 2026-12-10). | Same as above. |
