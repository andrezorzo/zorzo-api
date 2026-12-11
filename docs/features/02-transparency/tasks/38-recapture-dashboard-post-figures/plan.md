# Plan for F02-T38: Recapture the dashboard posts' figures

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Four review items that F02-T32 decided as fixes (its plan, "Triage" and "Fix tasks"), all on the figures of the
"Reading the dashboard" series, from F04-T12's
[`review-nits.md`](../../../04-agent-and-defenses/tasks/12-dashboard-posts/review-nits.md), section "zorzo-site:
dashboard figures". The code was read on zorzo-api `main` `2e9c9e2` (F02-T34 and F02-T35 merged) and zorzo-site
`main` `cafc12d` (2026-12-11):

- **The figures.** They live in zorzo-site `src/content/figures/<post>/`, one `figures.yaml` and its PNGs per
  post. F04-T12 captured them by hand (its `manual-check.md`, "How the figures were captured") from a local
  dashboard on a database seeded by `tools/browser-check/seed.py`, at 2× and reduced to 256 colours:
  - `overview-activity.png`, 1160 × 1132 (580 CSS px);
  - `overview-status.png`, 856 × 1188 (428 CSS px);
  - `trace.png`, 1568 × 2102 (784 CSS px, the 720–1279 px layout: header and claims side by side above the
    timeline).
- **The post column at 360 px.** `.content` has `max(20px, 80 × 360/1280 px)` = 22.5 px of padding on each side
  and the image a 1 px border, so a figure shows about 313 CSS px wide. `trace.png` is scaled by 313/784 = 0.40,
  so the timeline's 13 px rows render at about 5 px (T32-67).
- **T32-68.** `seed.py` writes spans with no model on every trace but the highlight trace, whose `answer` span has
  a `fallback_reason`. "Fallback" counts only questions with a model call (LLD "Activity figures"), so it is 1 of 1.
- **T32-69.** `seed.py` hashes `config/models.local.yaml` by default (one `ollama` entry per chain, none paid)
  and writes no `external_snapshots` row, so the chain has no paid entry and the uptime is unavailable.
- **T32-70.** The highlight trace's intent is `career` (`seed_trace`), and its third claim cites `[13, 99]`;
  `99` is no hit, so the page shows a bare `#99`. The day traces draw their intent from `career`, `projects`,
  `site` and `stack`, none of them an `intents.yaml` key.
- The posts' text doesn't change (decision "No corpus change").

## Criteria

### AC1

**Mark:** human review

**Scenario:** Given the zorzo-site branch built on zorzo-api `main` and served locally, when the reviewer checks
the trace figures, then:
- `figures.yaml` of `dashboard-trace-and-sources` lists two images, and `file` reports each at most 1224 px wide;
- each was captured from a crop at most 360 CSS px wide (`capture.md`), so at 360 px it is scaled by at least
  313/360 = 0.87: the timeline's 13 px rows render at 11 px or more and its 11 px fallback reason at 9.5 px or
  more;
- the screenshots of the post at 360 px in English and Portuguese (`post-360-en.png`, `post-360-pt.png` in this
  folder) show both figures, whose row text the reviewer reads without zooming.

### AC2

**Mark:** human review

**Scenario:** Given the two trace figures, when the reviewer reads the header's intent and the claims'
citations, then the intent is `about_andre`, a key of `domains/zorzo/src/domain_zorzo/intents.yaml`, and every
citation is a bracketed source number `[n]`, with no `#<id>`.

### AC3

**Mark:** human review

**Scenario:** Given the new `overview-activity.png`, when the reviewer reads the headline figures, then Fallback
is above 0 % and below the Success share, and `capture.md` gives the share the seed's rule predicts (the
traces with model calls, every `FALLBACK_EVERY`-th with a fallback), which the figure matches to one decimal.

### AC4

**Mark:** human review

**Scenario:** Given the new `overview-status.png`, when the reviewer reads it beside its `figures.yaml`, then
every stage's chain with remote entries ends with an entry marked paid, the uptime line shows a figure and its
window (not "unavailable"), and the English and Portuguese alt texts name the mode, the uptime, the providers, the
chains with the paid entry last and the budget gauge with its cutoff.

### AC5

**Mark:** document

**Scenario:** Given the two PRs, when the reviewer checks them, then:
- zorzo-site: each `figures.yaml` alt text and caption describes its new image (decision "Alt texts and
  captions"), and the PR's CI (the build, with its figures sync, and the tests) passes;
- zorzo-api: in F04-T12's `review-nits.md`, the rows of lines 57, 59, 60 and 61 end their Status cell with
  `**Status (F02-T38):** fixed`, and the row of line 57 says the figure was split into two crops.

## Contract

The contract doesn't change: no route, event or table. The seed writes rows of existing tables
(`external_snapshots`, `trace_spans` columns that already exist) into a throwaway database only.

## Contract verification

Nothing to verify.

## Decisions

- **No corpus change.** The figures, their alt texts and captions are zorzo-site files; the corpus files hold no
  image (zorzo-site LLD "7. Blog", *Figures*). No post sentence states a value the figures show, and the trace
  figures close the "Claims" and "Timeline" sections, top-level headings of the post in both languages. So no
  corpus post changes and no corpus version is needed.
- **The day traces' intents are real (T32-70).** `INTENTS` becomes `about_andre`, `projects_live`,
  `about_system` and `career_fact`, in place of `career`, `projects`, `site` and `stack`, so `rng.choice` draws
  the same index and every figure F02-T22 and F02-T35 measured stays. `RARE_INTENT` (`contact`) already is one.
- **Spans name the models of the models file the seed is given (T32-68, T32-69).** The seed reads its models file
  with `rag_dashboard.models_file.read_chains` (Django-free, the dashboard's own reader). A span's model and
  provider are those of its stage's first entry, as the recorder stores them (`model`, `provider` apart):
  `route` and `assess` from the `route` chain, `answer` from `answer`, `verify` from `judge`. A span with a
  fallback takes the chain's second entry (the first when there is one), with `fallback_reason`
  `rate_limited`. A step whose chain is empty keeps no model. With `config/models.yaml` the timeline then shows
  the chain the status figure shows.
- **Several traces call a model (T32-68).** Every day trace with spans (the last `DAYS_OF_SPANS`) gets the models
  above and constant tokens on its model steps. Every `FALLBACK_EVERY`-th of them (8, counted in insert order,
  so about 12 %) has a fallback on its `answer` span. The rule uses no random draw, so the generator's sequence
  and every measured figure stay. Latencies don't change, so `check.mjs`'s oracle (time per step, questions per
  day, spending) doesn't either.
- **Cost follows `paid`.** A span's `cost_usd` is `TRACE_COST` when its entry is paid, otherwise 0, and the
  highlight trace's cost is the sum of its spans' costs. With `config/models.yaml` the highlight trace's answer
  falls back to a free entry, so its cost is 0, which the spec already expects for free models.
- **An uptime snapshot (T32-69).** The seed writes one `external_snapshots` row, source `uptimerobot`, kind
  `uptime`, payload `{uptime_percent: UPTIME_PERCENT, from: now − UPTIME_DAYS, to: now}` (99.94 % over 30 days,
  shown as 99.9 %), and adds `external_snapshots` to `MUST_BE_EMPTY`.
- **The paid chain comes from `config/models.yaml` (T32-69).** The seed's default stays
  `config/models.local.yaml`, the browser check's setup (F02-T11 `manual-check.md`, "Setup"). The capture passes
  `config/models.yaml` to the seed and runs the dashboard with `MODELS_FILE=config/models.yaml`, so the hashes
  match and every chain with remote entries ends with the paid OpenRouter entry. The commands go in
  `capture.md`.
- **The highlight trace's header (T32-70).** Intent `about_andre` (a question about what he built, "his career,
  experience" in `intents.yaml`), and `model_config_version` set to the models file's SHA-256 as a stand-in, so
  the header shows the field the post's "The header" names instead of "—".
- **The other two figures keep F04-T12's framing.** Activity: 600 px viewport, 2×, "Status now" hidden by
  injected CSS. Status: 1536 px viewport, 2×, cropped to Status now, Active chain and Today's budget. No review
  item is about their size. Same width keeps the change to what they show.
- **The empty days of F02-T35 show.** With the default 30-day window, the questions-per-day chart has the
  empty day `EMPTY_QUESTION_DAY_BACK` (20 days back), a real case the post explains ("a day with no questions").
- **The capture is a committed script.** See the decision "How the capture is run".
- **Records.** `capture.md` in this folder: the zorzo-api and zorzo-site commits, the commands (database, seed,
  dashboard, capture, palette reduction with Pillow's `quantize(256)` as F04-T12), each image's size, the
  predicted fallback share (AC3), the browser check's run on the new seed (its summary line), and André's verdict
  on the figures.
- **The review's glyph at the gauge tip** (same row as T32-69) is not one of the task's items; the recapture
  shows whatever the gauge draws now, and the reviewer notes it in `review-nits.md` if it is still there.
- **PRs, order and risk.**
  - zorzo-api: `seed.py`, the capture script, this folder's records and F04-T12's `review-nits.md` statuses.
    Risk medium (`AGENTS.md`, "Merge, by risk": code, here a manual dev tool and a script); no CI, infra,
    migration or `AGENTS.md` change keeps it out of high.
  - zorzo-site: the figures folders only (images and `figures.yaml`). Risk medium: public post images and alt
    text the owner hasn't approved yet, as F02-T32 rated the task. Both need André's OK for this task.
  - Order: the zorzo-site PR merges first (it needs nothing new from zorzo-api `main`, since its section names
    already exist); the zorzo-api PR merges after it, so `review-nits.md` says "fixed" only once the figures are
    live.
- No library: nothing here is infrastructure. Playwright is already the browser check's dependency, and Pillow
  is only used to reduce the palette.
- **The trace figure's form (owned by this task; owner's decision, 2026-12-11): two crops of the dashboard's phone
  layout**, captured at a 390 px viewport, 3× device scale, each cropped to the panels (at most 360 CSS px, so at
  most 1080 px wide):
  - `trace-header-claims.png`: the header and the claims, the timeline hidden by injected CSS for this shot
    (`.t-steps{display:none}`, staged as F04-T12's activity figure), closing "Claims" / "Claims";
  - `trace-timeline.png`: the timeline panel alone, closing "Timeline" / "Linha do tempo".

  The options weighed:
  - One capture 1224 px wide (612 CSS px at 2×):
    - pro: one image, shown 1:1 on a 2× desktop screen;
    - con: at 360 px it is scaled by 313/612 = 0.51, so 13 px rows render at 6.6 px, which doesn't meet AC1's
      "reads at 360 px";
    - con: at 612 CSS px the dashboard is already in its phone layout (below 720 px), which puts the timeline
      before the claims, the reverse of the post's order.
  - One capture 1224 px wide of the phone layout (408 CSS px at 3×):
    - pro: one image, and it reads at 360 px (scale 0.77);
    - con: header, timeline and claims stacked make an image about 4,000 px tall, more than a phone screen and a
      half at 360 px and about 2,000 CSS px tall on desktop;
    - con: it closes only "Timeline", as today (F04-T12's kept nit "each figure closes only the last section").
  - Two crops of the phone layout (chosen):
    - pro: each reads at 360 px (scale 0.87 or more) and sits at the end of the section it shows;
    - pro: 3× keeps them sharp on a 2× desktop screen, where the column shows them at about 612 CSS px;
    - con: on desktop they show the phone layout enlarged (13 px rows at about 22 px), not the desktop page;
    - con: two alt texts and captions instead of one.
  - Two crops of the 720–1279 px layout (header and claims side by side, then the timeline):
    - con: the timeline spans the whole stage (about 770 CSS px), so its crop reads no better than today.
- **The seeded scene (owned by this task; owner's decision, 2026-12-11): the browser check's seed changed in place**
  (one scene for the check and the figures), as the decisions above describe, and the highlight trace's third
  claim cites `[13]` only, `#99` removed. The figures then come from a scene the browser check's oracle verifies.
  The `#99` case was only F02-T11's manual step 4 ("`#99` lights nothing"). `check.mjs` asserts the claim's
  `data-cites="3"`, which stays. `test_trace_page.py` already covers an off-hits citation's `#<id>`.
  The options weighed:
  - The seed changed in place, `#99` removed (chosen):
    - pro: one seed, one trace id, the figures verified by the same oracle;
    - con: the browser check no longer shows an off-hits citation (covered by the page test, not by the
      highlight script).
  - The seed changed in place, plus a second "figure trace" (the highlight trace keeps `#99` and `career`
    stays there):
    - pro: the browser check keeps every case;
    - con: the seed prints two ids and its usage and `check.mjs`'s setup notes change;
    - con: one trace with a fake intent stays in the scene.
  - A separate figures seed (`tools/figures/seed.py`):
    - pro: the browser check's seed doesn't move;
    - con: a second scene to keep in step with the schema, with no oracle checking it.
  - Also asked within this decision: whether the figure trace should show a tool call (a `tools` row and its
    tool row, which "Timeline" explains). Decided: no; no review item asks for it, and it brings the
    marks and legend into the figure.
- **How the capture is run (owner's decision, 2026-12-11): a committed script**, `tools/browser-check/figures.mjs`
  (`node figures.mjs <base-url> <trace-id> --out <dir>`), which writes the four PNGs with their viewports, device
  scales, injected CSS and crops, so a later recapture (F04-T12's kept nit: per-language images) is one command.
  - pro: the framing is reviewable and repeatable, not prose in a record;
  - con: about 80 lines of code to review in a task that was only images.
  - Discarded: the commands and the Playwright calls written in `capture.md`, as F04-T12 did.
- **Alt texts and captions** (drafts for André's review with the figures; the activity figure's stay, since it
  still shows what they say):
  - `trace-header-claims.png`, section "Claims" / "Claims":
    - alt EN: "The top of a trace page on a phone: the header with the outcome, question, total time, cost,
      language, intent and corpus version, then the claims with their verdicts and the numbers of the sources
      they cite."
    - alt PT: "O topo de uma página de trace no celular: o cabeçalho com o resultado, a pergunta, o tempo total,
      o custo, a língua, o intent e a versão do corpus, e depois as claims com seus vereditos e os números das
      fontes que citam."
    - caption EN / PT: "A trace's header and claims. Example data from a local test database, not the live
      site." / "Cabeçalho e claims de um trace. Dados de exemplo de um banco de teste local, não do site no ar."
  - `trace-timeline.png`, section "Timeline" / "Linha do tempo":
    - alt EN: "The timeline of the same trace on a phone: one row per step with its bar on the total time, its
      time, its model and provider or no model call, tokens and cost, the answer step marked fallback with its
      reason."
    - alt PT: "A linha do tempo do mesmo trace no celular: uma linha por passo com sua barra sobre o tempo
      total, o tempo, o modelo e o provedor ou nenhuma chamada de modelo, os tokens e o custo, e o passo answer
      marcado como fallback com o motivo."
    - caption EN / PT: "A trace's timeline. Example data from a local test database, not the live site." / "A
      linha do tempo de um trace. Dados de exemplo de um banco de teste local, não do site no ar."
  - `overview-status.png`:
    - alt EN: "The right column of the dashboard overview: the status panel with the mode, the uptime over 30
      days and the providers, the active chain with each stage's models in fallback order and the paid entry
      last, and the budget gauge with the paid cutoff marked."
    - alt PT: "A coluna da direita da visão geral do painel: o painel de status com o modo, o uptime de 30 dias
      e os provedores, a cadeia ativa com os modelos de cada stage em ordem de fallback e a entrada paga por
      último, e o medidor de orçamento com o corte do pago marcado."
  - Each `figures.yaml` header comment names F02-T38 beside F04-T12.

## Files and interfaces

zorzo-api:
- `tools/browser-check/seed.py`:
  - `INTENTS` with the real names;
  - `FALLBACK_EVERY`, `UPTIME_PERCENT`, `UPTIME_DAYS`, the span tokens, and `STAGE_OF` (step → models file stage);
  - `seed_days` writes model, provider, tokens and cost on model steps, and the fallback rule;
  - `seed_snapshot(conn, now)`, new;
  - `seed_trace` with intent `about_andre`, the claim `[13]`, its spans' models from the chains, cost from
    `paid` and `model_config_version`;
  - `MUST_BE_EMPTY` with `external_snapshots`; the docstring says what the scene holds and that the figures are
    captured from it.
- `tools/browser-check/figures.mjs` (new): `node figures.mjs <base-url> <trace-id>
  [--out <dir>]`; writes `overview-activity.png`, `overview-status.png`, `trace-header-claims.png` and
  `trace-timeline.png`.
- `docs/features/04-agent-and-defenses/tasks/12-dashboard-posts/review-nits.md`: the four statuses (AC5).
- This folder: `capture.md`, `post-360-en.png`, `post-360-pt.png`.

zorzo-site:
- `src/content/figures/dashboard-trace-and-sources/`: `trace.png` removed; `trace-header-claims.png` and
  `trace-timeline.png` added; `figures.yaml` with the two entries.
- `src/content/figures/dashboard-overview-activity/overview-activity.png`: replaced; `figures.yaml`'s header
  comment.
- `src/content/figures/dashboard-overview-status/overview-status.png`: replaced; `figures.yaml` with the new alt
  texts.

## Existing tests that change

None. No pytest reads `seed.py`, and no zorzo-site test names these figures. The browser check (`check.mjs`,
`values.mjs`) doesn't change: its oracle reads latencies, counts and spending, which the seed keeps, and it
asserts the third claim's `data-cites="3"`, which stays. It is run once on the new seed and its summary goes in
`capture.md`.

## Data change

None in a real database. The browser check's seed changes (see "Decisions"); it only writes a throwaway
`*_check` database.

## Documents updated

None. No LLD or HLD section records the seed, the figures or their framing. zorzo-site's LLD "7. Blog",
*Figures*, already allows several figures per section and any image format it lists.
