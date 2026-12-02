# F02-T12 manual check (AC4)

The reviewer compares the trace page's sources table with the prototype (`../../prototype/screens/trace-*.jpg`)
at 390, 820 and 1536 px and checks that nothing scrolls sideways at 360 px.

## Script

1. Bring up the stack as in `../01-trace-page/manual-check.md` (steps 1 and 2), with a corpus ingested and active.
2. Ask a question whose answer retrieves passages; follow the trace link.
3. At 1536 and 820 px the sources table has the columns #, document, excerpt, similarity and rerank; the
   excerpt is whole and wraps; a hit that only the full-text search found shows "—" as its similarity; the
   scores have no bars; a legend under the table explains both scores.
4. At 390 px each hit is a card, and each score carries its label ("similarity" / "similaridade", "rerank").
5. At 360 px, the page doesn't scroll sideways.
6. A trace stored before F02-T12 (hits with `score` only) shows T01's table with the one score.

## Run of 2026-12-02 (implementer)

gunicorn on a scratch database (dropped afterwards) holding a trace written by the real API with the fake
model provider. Screenshots in `screens/`: `trace-sources-1536.png`, `trace-sources-820.png`,
`trace-sources-390.png` and `trace-sources-390-pt.png`. A Playwright check found nothing wider than the
viewport at 360, 390, 820 and 1536 px in both languages; 360 px was measured, not screenshotted.

Reviewed by André on 2026-12-02: approved against the prototype at every width.
