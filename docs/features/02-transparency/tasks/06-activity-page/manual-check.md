# F02-T06 manual check (AC5)

The reviewer opens `/dash/` with seeded rows and compares it with the prototype
(`../../prototype/screens/dash-*.jpg`) at 1536, 820 and 390 px, and checks that nothing scrolls sideways at
360 px. AC5 covers the panels this task builds (headline figures, topics, most cited sources, questions per
day, recent questions); the status, active chain, budget, daily spending and time-per-step cells stay empty
until F02-T07, F02-T08 and F02-T11.

## Script

1. With Postgres up, make a migrated database with the fixture corpus active and about 30 days of traces
   (any mix of outcomes, intents, latencies, session hashes, claims citing the corpus's chunks, and spans
   with tokens and a few fallbacks).
2. Serve it: `APP_ENV=local DATABASE_URL=<that database> uv run gunicorn --chdir apps/dashboard --bind
   127.0.0.1:8001 rag_dashboard.wsgi:application`, and open http://127.0.0.1:8001/dash/?lang=pt.
3. At 1536 px, compare with `dash-desktop.jpg`: three columns, the first with headline figures, topics and
   most cited sources, the second with questions per day and recent questions, the third empty; the
   prototype's tokens and type (Roboto for text, JetBrains Mono for figures), the unit small after each
   headline figure, the window switch marking 30 days.
4. At 820 px, compare with `dash-tablet.jpg`: two columns, in the order headline figures, questions per day
   (wide), topics, recent questions (wide), most cited sources (wide).
5. At 390 px, compare with `dash-phone.jpg`: one column in the order headline figures, questions per day,
   recent questions (one card per row), topics, most cited sources.
6. At 360 px, no part scrolls sideways or is cut at the right edge.
7. Click "7 days" and "EN": the figures change, the window and the language keep each other.

## Run of 2026-12-02 (implementer)

A throwaway database (fixture corpus, 367 traces over 30 days, seeded by a script with SQL) served by
gunicorn with `APP_ENV=local`; screenshots by headless Chrome at each width, in Portuguese, in `screens/`:

- `dash-desktop.png` (1536 px), `dash-tablet.png` (820 px), `dash-phone.png` (390 px), `dash-narrow.png`
  (360 px), and `dash-desktop-7-days-en.png` (1536 px, `?window=7`, English).
- The built panels sit in their prototype cells at each width, in the prototype's order; at 360 px nothing
  is cut or scrolls sideways (the long titles of the cited sources end in an ellipsis, as in the prototype).
- Topics show each intent's share and question count (plan, "Topics": label, share and count are visible text).
- Differences seen: the empty cells of the later tasks' panels (expected); topics and kinds show as stored
  (`career_fact`, `faq`, plan decision); "reused answer" ("resposta reaproveitada") is cut by the outcome
  column on the desktop table, as the prototype cuts "não está nas fontes".

Reviewed by André on 2026-12-02: approved against the prototype at every width.
