# Manual check: the round-1 post (AC4)

Date: 2026-12-07. Page: zorzo-site `blog/2026-12-07-free-models-round-1.html`, built by `tools/build_posts.py`
from `blog/rounds/2026-12-07-free-models-round-1/`, served with `npm run serve`.

Screenshots in `screens/`, full page, both languages: `round-1-<en|pt>-<360|390|820|1536>.png`.

What was checked:
- The prose wraps at every width, with nothing overlapping.
- Nothing scrolls sideways at 360 px: each stage's table sits in its own `table-scroll` region, which scrolls on
  its own (focusable, labelled by stage); at 360 and 390 px only the candidate and date columns show until the
  region is scrolled.
- Both languages render, switched by `?lang=` and the bar's toggle.
- The measurements header lists every run's model-config hash (about 24), faithful to the data but noisy.

**Owner's verdict (André, 2026-12-07):** approved. "The design isn't that good, but it works": the layout
can improve in a later task.
