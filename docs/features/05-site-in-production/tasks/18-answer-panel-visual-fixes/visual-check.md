# F05-T18 visual check (AC1, AC2)

On 2026-12-18 the owner looked at the screenshots below, taken from the browser tests' build of zorzo-site
`f05-t18` (`npm run build:test`, served with `tools/serve.py`), with the brain running (`?debug`, the debug line
hidden) and the answer drawn from the test streams.

| Screenshot | What to look at | Verdict |
| --- | --- | --- |
| `answer-end-390-en.png` | 390 × 844, English, end of a long answer: "New conversation" and the contact options sized like the sources' links | ok |
| `answer-end-390-pt.png` | The same in Portuguese: "Nova conversa" and the contact options | ok |
| `card-over-steps-1440.png` | 1440 × 900, chunk 2's card ("FAQ › Cloud") over the steps panel: the card's text reads cleanly. Before: F05-T10's `brain-card-desktop.png` | ok |
| `card-over-steps-1280.png` | 1280 × 720, a chunk card over the steps panel, the most overlap | ok |
| `card-over-brain-1440.png` | 1440 × 900, a chunk card over the brain, clear of the panels: it still looks like the HUD (border, corner marks, tint) | ok |
| `hub-card-1440.png` | 1440 × 900, no answer, the "Résumé" hub card | ok |
| `card-over-answer-390.png` | 390 × 844, a tapped chunk's card over the answer panel | ok |

**Verdict:** approved as captured (near-opaque card fill, 12 px phone texts).

Each "over the steps panel" shot was taken only once the card's box intersected `#telemetry`'s box. The capture
script was a throwaway in the session's scratchpad, as the plan says; after the tap it advances the frozen clock
(`page.clock.runFor`) so the card is placed and faded in, since the card moves on `requestAnimationFrame`.
