# F04-T04 manual check (AC4)

The new parts checked at 1536, 820 and 390 px in English and 390 px in Portuguese (360 px also for the trace
page), in two parts: the site's steps list and answer panel, and the trace page. André's verdict closes it.

## 1. The site

### Script

A throwaway Playwright config and spec (not committed), run from the zorzo-site worktree with its pinned
Playwright (1.64.1), headless Chromium with SwiftShader WebGL and reduced motion:

1. Serve the site with `tools/serve.py` on a free port, the e2e fixtures' routes (`tests/e2e/fixtures.ts`:
   the fixture corpus, a healthy API, the Turnstile stub) and the hand-written `tests/fixtures/streams/tools.sse`.
2. Ask "What projects has he built?" in the browser locale of each language and screenshot the page, the answer
   panel and, on landscape screens, the steps list.
3. Portrait screens (820 and 390 px wide) hide the steps list once the answer opens (`assets/styles.css`,
   `max-aspect-ratio: 17/20`, `.has-answer .telemetry`, as before this task). To show it there, the
   question goes through `serve.py` to a throwaway local server that sends `tools.sse` up to its first
   `token`, then holds for 20 s. The screenshot is taken while it holds, after the `tools` line.
4. Check:
   - every tool line is readable and not cut off, in order, before the `tools` line;
   - the answer panel shows the citations `[1]`, `[1]`, `[2]`, the struck-through claim, "Sources · 2", and
     item `[2]` "Projects list" with its link.

### Run of 2026-12-06 (implementer), zorzo-site `feature/f04-t04-tool-steps`

| Width | Language | Screenshots | Result |
| --- | --- | --- | --- |
| 1536 | en | [page](site-desktop.png), [steps](site-desktop-steps.png), [answer](site-desktop-answer.png) | steps list top right with the four tool lines in full; answer panel with the projects-list source and its link |
| 820 | en | [page](site-tablet.png), [steps](site-tablet-steps.png), [answer](site-tablet-answer.png) | steps list across the top while the stream runs; answer panel as above |
| 390 | en | [page](site-phone.png), [steps](site-phone-steps.png), [answer](site-phone-answer.png) | tool lines fit on one line each; answer panel as above |
| 390 | pt | [page](site-pt-phone.png), [steps](site-pt-phone-steps.png), [answer](site-pt-phone-answer.png) | "abrindo “How this site works” · 40 ms", "buscando nas perguntas frequentes · 85 ms", "listando os projetos · 3 ms", "… · reaproveitado"; "Fontes · 2", "[2] Lista de projetos" |

Observation, not from this task: the source link under an item (`.src-link`) is small at 390 px. A chunk's
link uses the same style.

## 2. The trace page

### Script

1. A throwaway database: migrated and the fixture corpus ingested with the fake embedder (`tests/conftest.py`,
   `create_migrated_database` and `ingest_fixture_corpus`, called from a throwaway script).
2. Seed one trace like AC3 part 1 with SQL and no model call. It is `projects_live`, with two FAQ hits (excerpt,
   similarity, rerank) and spans `guard`, `route`, `retrieve`, `rerank`, `tools`, then three tool spans:
   `get_document` `site-design` ok, `list_projects` ok, `get_document` `site-design` ok with cache hit.
   After them come `assess`, `answer` and `verify`. The stored `tool` events return `site-design`'s two chunks.
   The claims cite a hit, the second `site-design` chunk and the `list_projects` tool source (url
   `https://github.com/andrezorzo/zorzo-api`).
3. Serve it: `APP_ENV=local DATABASE_URL=… uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8024
   rag_dashboard.wsgi:application`.
4. Open `/dash/t/<id>?lang=en` at 1536, 820, 390 and 360 px, and `?lang=pt` at 390 px (full-page screenshots), and
   read `scrollWidth − clientWidth`.
5. Check:
   - the tool rows set apart from the steps (indented under `tools`), with tool, argument, status and cache hit readable;
   - the header "8 steps · 3 tool calls · 0 fallbacks";
   - the tool passages numbered after the hits, with their marks, and the tool source's link;
   - nothing scrolls sideways at 360 px.

### Run of 2026-12-06 (implementer), zorzo-api `feature/f04-t04-tool-steps`

`scrollWidth − clientWidth` was 0 at every width.

| Width | Language | Screenshot | Result |
| --- | --- | --- | --- |
| 1536 | en | [trace-desktop.png](trace-desktop.png) | three `tool` rows under `tools`, "get_document · site-design · ok · cache hit" in the model column; passages 3 to 5 with marks; the link |
| 820 | en | [trace-tablet.png](trace-tablet.png) | the same, the timeline in its stacked layout |
| 390 | en | [trace-phone.png](trace-phone.png) | timeline rows stacked; one card per source, marks under the title |
| 390 | pt | [trace-pt-phone.png](trace-pt-phone.png) | "3 chamadas de ferramenta", "do cache", the Portuguese legend |
| 360 | en | [trace-360.png](trace-360.png) | no sideways scroll |

During the run, the first layout put the tool name in the step column. At 1536 px it was cut off
("get_docum…"), so the tool rows now show `tool` in the step column and "<tool> · <argument> · <status>" in the
model column. The screenshots above are of that layout.

Observation, not from this task: at 1536 px the cited number badge in the sources table's first column wraps
("[1" over "]"). Cited hits already showed it this way before this task.

## 3. The owner's verdict

Approved by André on 2026-12-07, after reviewing the screenshots above. The two pre-existing layout issues (the cited badge wrapping at 1536 px, the small `.src-link` text at 390 px) are in `review-nits.md`.
