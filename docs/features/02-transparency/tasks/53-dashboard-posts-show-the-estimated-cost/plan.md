# Plan for F02-T53: The dashboard posts show the estimated cost

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

F02-T51 (#319) put an estimated cost beside each real cost of the dashboard ("Estimated cost", `GLOSSARY.md`;
`docs/lld.md` section 8 "Dashboard pages", "Estimated cost"), and its plan left the "Reading the dashboard" posts
and their figures to this task. Read on zorzo-api `main` `d49db526` (F02-T52 merged, so the trace page also has
the reused-answer note) and zorzo-site `main` `977fc99` (2026-12-19):

- **The posts.** "Dashboard posts" are the corpus posts of the series "Reading the dashboard" / "Lendo o painel"
  in `domains/zorzo/src/domain_zorzo/corpus/`: part 1 `reading-the-dashboard`, part 2
  `dashboard-overview-activity`, part 3 `dashboard-overview-status`, part 4 `dashboard-trace-and-sources`, part 5
  `dashboard-defenses`, each in `-en.md` and `-pt.md`. Only parts 3 and 4 describe costs. Today they describe only
  the real cost.
- **The page texts the posts must match** (`trace.html`, `activity.html`, `views.py`, the `pt` catalog):
  - "Estimated cost" / "Custo estimado" in the trace header, after "Total cost";
  - "est. US$ …" under the cost of each timeline row with a model;
  - the line under the timeline and under the budget panel: "Estimated cost: the stored tokens at the paid model's
    price in the models file now (…). It assumes no free model answered, so it is not money spent.";
  - "estimated cost per answer" / "custo estimado por resposta" in the budget panel;
  - "estimated" / "estimado" in the daily spending's legend and table, with an outlined column per day;
  - with no paid price for every stage: "—", and "No estimate: the models file has no paid price for every
    stage." / "Sem estimativa: o arquivo de modelos não tem preço pago para todas as etapas.".
- **The figures** are zorzo-site files, one PNG per language since F05-T12 (`src/content/figures/<post>/`,
  `figures.yaml`), captured by `tools/browser-check/figures.mjs` from the scene `tools/browser-check/seed.py`
  writes (F02-T38's `capture.md`, F05-T12's `capture.md`). Four of them show a cost panel and change:

  | Figure (`-en`, `-pt`) | Post, section | What the estimate adds |
  | --- | --- | --- |
  | `dashboard-overview-status/overview-status` | part 3, "Today's budget" | "estimated cost per answer" and the price line in the budget panel |
  | `dashboard-overview-status/daily-spending` | part 3, "Daily spending" | the outlined columns, the legend, the price line |
  | `dashboard-trace-and-sources/trace-header-claims` | part 4, "Claims" | "Estimated cost" in the header |
  | `dashboard-trace-and-sources/trace-timeline` | part 4, "Timeline" | "est." on each model row, the price line |

  `sources-found` and the other posts' figures show no cost and stay.
- **The scene's spending.** With `config/models.yaml`, the seed's spans are free (cost 0) and priced at US$ 0.10 /
  0.50 per Mtok; each model span (1,800 / 60 tokens) is estimated at US$ 0.00021, so a day of 2 to 6 traces is
  about US$ 0.002 to 0.005. Its `budget_daily` rows are random draws of US$ 0.01 to 0.07, unrelated to the
  traces. So in the scene the real spending is about ten times the estimate, which a consistent world can't
  produce (the estimate prices every stored call at the paid ceiling), and the outlines sit inside the real
  columns: F02-T51's `manual-check.md` saw an outline only on the day with no spending (decision D3).
- **Room in the posts.** Measured with `test_corpus_posts.py`'s method (the ingest's chunker,
  `estimate_tokens`): part 3 is 1,336 (en) and 1,413 (pt) tokens, part 4 1,508 and 1,584, against
  `CONTEXT_MAX_TOKENS` 2,500.
- **Eval cases on these posts:** `golden` `en-dashboard-budget`, `pt-dashboard-budget` (part 3),
  `en-dashboard-trace`, `pt-dashboard-trace` (part 4) and `en-`/`pt-dashboard-pages` (part 1).

Size: not a small task (it changes two repositories, and corpus text), so it has this `plan.md`.

## Criteria

### AC1

**Mark:** human review

**Scenario:** Given the branch's `dashboard-overview-status` and `dashboard-trace-and-sources` (and
`reading-the-dashboard`, its Trace bullet), in English and Portuguese, when the reviewer compares them with "Proposed
corpus text" below, then each changed passage is that text word for word (the owner approved it with this
plan), `reviewed_by_owner` stays `true`, `updated` is the implementation's date, and the posts say what the
pages show: the estimate beside the real cost on the trace header, each model row ("est.") and the budget
panel, the outlined daily columns, the price it uses (the paid entry of each step's stage, from the models file
now), that it is never spending and feeds neither the gauge nor the cutoff, and why it shows "—". The corpus
tests pass: `tests/ingest/test_corpus_posts.py` (each post opens whole within `CONTEXT_MAX_TOKENS`, the
formatting rules, the same blocks in both languages), `tests/ingest/test_corpus_values.py` and
`tests/dashboard/test_post_values.py`.

### AC2

**Mark:** human review

**Scenario:** Given the zorzo-site branch built with `ZORZO_API_DIR` set to this task's zorzo-api branch, when the
reviewer opens the eight new PNGs and the two `figures.yaml`, then:
- `overview-status-{en,pt}` show "estimated cost per answer" beside "average cost per answer" and the price line;
- `daily-spending-{en,pt}` show, on every day of the last 14 that has questions, an outlined estimate column above
  that day's spending column, the legend "spending" / "estimated" and the price line;
- `trace-header-claims-{en,pt}` show "Estimated cost" after "Total cost US$ 0"; `trace-timeline-{en,pt}` show
  "est." on each model row and the price line under the timeline;
- each page's text is in the figure's language, and each alt text, in both languages, is the one in "Alt texts
  and captions" below;
- `capture.md` records the commands, the sizes and the owner's verdict on the figures;
- the zorzo-site PR's CI passes (the build with its figures sync, `tests/e2e/figures.spec.ts`'s size and
  format checks).

### AC3

**Mark:** document

**Scenario:** Given two local candidates of the corpus, ingested with the local embedder and never activated (the base: this branch's parent commit's corpus; the final: the branch's), when
`--dataset golden --layer retrieval` and `--dataset facts --layer retrieval` run on each with no API key in the
environment, then `eval-run.md` records recall and MRR per language for both, every case that found its expected
sources on the base still finds them on the final (the six dashboard cases above among them), no language's MRR
drops by more than 0.05 (or the drop is explained case by case and the owner accepts it), every report's
`spent_usd` is 0, and the file says the gated pre-release run and the activation are the first production
ingest's, after merge (`docs/lld.md` "6.1 Corpus version").

## Contract

The contract does not change: no route, stream event or table is created, changed or removed. The corpus posts'
frontmatter keeps its schema; the seed (D3) writes rows of existing tables into a throwaway database only.

## Contract verification

Nothing to verify in the contract.

## Decisions

- **D1, AC3 reworded to the local retrieval check (owner's decision, 2026-12-19).** AC3 as first written asked for
  an eval run that passes and an activation. Activation in production needs the corpus job (F05-T05, in
  progress), a local activation never reaches visitors, and a pre-release run calls the paid eval judge
  (OpenRouter, F02-T15 and F02-T44), which `AGENTS.md` "Costs" forbids without the owner's ask. Why the local
  retrieval check: no billable call; it measures what a text change can break (whether the dashboard cases still
  find their posts); it is the rule of the last two corpus changes (F05-T21, F03-T07), so `eval-run.md` reads like
  theirs. The gated generation metrics are measured by the first production ingest's pre-release run, before
  activation. Set aside: a paid pre-release run with a local activation (a billable run for an activation
  production never sees, and production runs its own anyway); moving AC3 to the first production ingest with no
  check here (a lost golden source would only show in production). The plan commit rewrites AC3 in `task.md`.
- **D2, part 1 fixes its Trace bullet only (owner's decision, 2026-12-19).** Part 1 (`reading-the-dashboard`, the
  series' overview post) stays a tour, but its "What each page reads" bullet for the trace was incomplete: since
  F02-T51 the trace page also reads the models file (the price), and since F02-T52 the chunks a reused answer
  cites. Why: the list of reads becomes true again with one bullet, and `golden` `*-dashboard-pages` already
  checks part 1 in the retrieval check. Set aside: no change (the bullet stays wrong); a sentence on the estimate
  in "The pages" too (repeats part 3 in a post meant to point to the others).
- **D3, the figures' spending comes from the estimate, `--paid-share 0.25` (owner's decision, 2026-12-19).** The
  seed gains a flag, `--paid-share <fraction>`, with which each `budget_daily` row is that share of its day's
  estimate; the capture passes 0.25. Why: the scene becomes consistent (spending below the estimate, as when most
  answers come from free models); every day with questions shows a filled column under a taller outline and the
  day without a row shows its outline alone, the "free models answered" case the post describes; without the
  flag nothing changes, so the browser check's oracle and every figure F02-T22, F02-T35 and F05-T12 measured
  stay. Accepted: about 30 lines of seed code and three tests (the code review loop applies); at the real price
  the outlines are a few pixels tall against the US$ 0.10 cap the axis covers, and the gauge's arc is a sliver;
  the figures' scene and the browser check's differ in the spending rows. A different share after the owner sees
  the capture is a rerun, not a code change. Set aside: the seed as it is (real columns about ten times the
  estimate, contradicting the posts, and an outline on one day only); always deriving the spending (moves the
  check's values, and `models.local.yaml` has no estimate to derive from).
- **D4, part 4 also describes F02-T52's reused answer (owner's decision, 2026-12-19).** F02-T52 (#322) added to
  the trace page a note for a reused answer (the steps after `cache` didn't run, a link to the earlier answer's
  trace while it is public) and a "Sources of the reused answer" section, and changed no post. Part 4 gains two
  short passages on them (marked D4 in "Proposed corpus text"). Why: the same corpus version, retrieval check and
  owner review, and part 4 then matches the trace page; its estimate text already speaks of a reused answer. Set
  aside: a new task (a second corpus version and check for two passages).
- **D5, part 3 defines the estimate in a new last section (owner's decision, 2026-12-19).** "Estimated cost" /
  "Custo estimado" holds the definition (price, step-to-stage map, never spending, the "—"), and each of "Today's
  budget", "Daily spending" and "Average cost per answer" gets a short, self-contained passage. Why: one
  definition, and each section's chunk still answers its own question (retrieval reads chunks, not the post).
  Accepted: a sixth heading. Set aside: the definition split across the three sections (repeated, or each part
  incomplete).
- **The approved text (owner's decision, 2026-12-19):** the corpus passages in "Proposed corpus text" and the alt
  texts and captions in "Alt texts and captions", as written.

- **The figures' scene: `config/models.yaml`** (owned by this task). It is the production file: each of `route`,
  `answer` and `judge` ends in the paid OpenRouter entry with a price (US$ 0.10 / 0.50), so the estimate shows, the
  chain shows (the seed hashes the same file), and the price line names the production price. Set aside: a
  figures-only file with a higher price, which would make the outlines taller but print a price the site doesn't
  pay.
- **The posts state no price, model or count of the estimate.** They name "the paid entry's price in the models
  file now" and point to the line under each estimate, which names it. Why: a price in the text would need a
  `test_corpus_values.py` row and a new corpus version at each price change; the page already prints it. So no
  new `Stated` row.
- **Step names in code font.** Part 3's new section names the steps as the trace page does (`route`, `tools`,
  `assess`, `reformulate`, `answer`, `repair`, `verify`), plain inline code, which the code-reference check
  ignores (no repository path).
- **Part 2 and part 5 don't change.** Part 2 (activity) and part 5 (defenses) show no cost.
- **No eval-set change.** No `golden` case is added for the estimate: the criteria don't ask for one, and a new
  case moves the eval set's version and the trend's comparison. The six dashboard cases already check that the
  changed posts are still found.
- **The retrieval check (D1):** as F05-T21's `eval-run.md`. Two local candidates, ingested with
  `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> uv run python -m rag_ingest --source <folder>` with the
  local embedder (Ollama `bge-m3`), never activated: the base from an extract of this branch's parent commit's
  corpus (`d49db526` unless `main` moves), the final from the branch's last corpus commit. Eval:
  `APP_ENV=local DOMAIN=zorzo MODELS_FILE=config/models.local.yaml EVALS_FILE=<a copy of config/evals.yaml with
  the judge on Ollama, unpaid, budgets 0> uv run python -m rag_evals --version <N> --dataset <golden|facts> --layer
  retrieval`, under `env -i` (no API key; `infra/.env` never loaded). Each case is compared base to final. If an
  intermediate text loses a case's source, the implementer brings the case and its ranks to the owner with a
  rewording; the eval set is never changed to pass.
- **The capture.** As F05-T12's `capture.md` ("Dashboard (zorzo-api)"), with D3's flag: a throwaway database
  (`*_check`), `seed.py <url> config/models.yaml --evals --paid-share 0.25`, the dashboard with
  `MODELS_FILE=config/models.yaml`, `figures.mjs … --lang en` and `--lang pt`. Only the four figures of the table
  above are copied into zorzo-site; the other eight PNGs the script writes are discarded. Palette reduction as
  before (Pillow `quantize(256, method=MAXCOVERAGE)`); if it blurs the outline's stroke or the "est." text, that
  figure is kept in full colour, as `time-per-step` is, and `capture.md` says which.
- **Day labels.** The new figures carry the capture's dates; `sources-found` keeps F05-T12's. Accepted: the
  captions say the data is an example.
- **D3, the seed's rule.** `--paid-share` takes a number from 0 to 1. After every trace is written (the
  day traces, the edge cases and the highlight trace), each `budget_daily` row's `cost_usd` becomes
  `share × that day's estimate`, the estimate computed as the oracle computes it (the `estimated` per day of the
  expected file, `paid_prices` and the ledger's model spans), rounded half up to six decimals; `requests` stays.
  The day without a row (`EMPTY_SPEND_DAY_BACK`) stays without one. The random draws of the budget still happen,
  so the generator's sequence and every other value stay. The ledger's budget takes the new values, so the
  expected file's `spend` matches the rows. With a models file without a paid price for every stage, the seed
  refuses the flag (exit 2, nothing written), since there is no estimate to derive from. A share outside 0 to 1
  is a usage error (exit 2).
- **Review loop and merge tier.** zorzo-api: `simplify`, then `code-review` high, on the diff (seed code, its
  tests, corpus text). No `security-review`: the diff touches no log, secret, configuration reader, error,
  authentication or sink (the corpus goes through the site's unchanged build; the seed writes a throwaway
  database). zorzo-site: images and `figures.yaml` only, reviewed in AC2. Both PRs are the medium tier (corpus text,
  public images and alt texts, code): the owner authorizes each.
- **PR order.** zorzo-site first (its figures need nothing new from zorzo-api `main`: `figures.yaml` names
  existing sections), then zorzo-api, whose `capture.md` cites the zorzo-site commit.
- **Library verdict:** the task builds no infrastructure.
- **Implementer's decisions:** the seed's helper names and where the update runs; `capture.md`'s layout; the
  wording of `eval-run.md`. Never the corpus text, the alt texts or the captions: a change to them goes back to
  the owner.

## Proposed corpus text

The owner approves these passages with the plan. Each block says where it goes; every other line of the posts
stays. `updated:` becomes the implementation's date in each changed post.

### Part 3, `dashboard-overview-status-en.md`

**"Today's budget", a new last paragraph:**

> The estimated cost the panel shows beside the average cost per answer never reaches this table. Neither the
> gauge nor the paid cutoff reads it, so an estimate past the cap stops nothing.

**"Daily spending", a new last paragraph:**

> Each day also has an outlined column, on the same scale, which grows to fit it: what that day's questions
> would have cost at the paid price, and a legend names spending and estimated. It counts every question asked
> that day, the hidden and removed ones included. A day only free models answered has an outline and no column.
> With no paid price for every stage in the models file, the chart shows only the spending.

**"Average cost per answer", a new paragraph after the first:**

> Beside it, the estimated cost per answer is the mean, over the same answers, of what each would have cost at
> the paid price, so the two compare one for one. A reused answer counts only its own calls, such as the
> router's. It shows a dash with no answer in the window, or with no paid price for every stage.

**A new last section:**

> # Estimated cost
>
> The agent answers with free models first, so most real costs on the dashboard read US$0. The estimated cost
> shows, beside them, what the same model calls would have cost had each run on the paid model. It takes each
> step's stored tokens in and out and prices them at the paid entry of the stage the step calls: the route stage
> for `route`, `tools`, `assess` and `reformulate`, the answer stage for `answer` and `repair`, and the judge
> stage for `verify`. The price is the one the models file the dashboard reads gives now, the most the paid entry
> may charge, so the estimate leans high, and a past answer is priced at today's price. The line under each
> estimate names that price.
>
> The estimate is a figure of the pages only. It is never spending: it never reaches the `budget_daily` table,
> the gauge, the paid cutoff or the cap, and nothing the API runs reads it. It counts only the model calls a
> trace stored, so a step the request's deadline cut adds nothing.
>
> It needs a paid price for each of the route, answer and judge stages. When one is missing, or the models file
> can't be read, every estimate shows a dash, with the line "No estimate: the models file has no paid price for
> every stage." A price is never borrowed from another stage, so an estimate shown always covers every model call
> stored.

### Part 3, `dashboard-overview-status-pt.md`

**"Orçamento de hoje", um novo último parágrafo:**

> O custo estimado que o painel mostra ao lado do custo médio por resposta nunca entra nessa tabela. Nem o
> medidor nem o corte do pago o leem, então uma estimativa acima do teto não para nada.

**"Gasto diário", um novo último parágrafo:**

> Cada dia tem também uma coluna só com contorno, na mesma escala, que cresce para cabê-la: o que as perguntas
> daquele dia teriam custado ao preço pago, e uma legenda nomeia gasto e estimado. Ela conta toda pergunta feita
> naquele dia, incluídas as ocultas e as removidas. Um dia em que só modelos gratuitos responderam tem o contorno
> e nenhuma coluna. Sem preço pago para todos os stages no arquivo de modelos, o gráfico mostra só o gasto.

**"Custo médio por resposta", um novo parágrafo depois do primeiro:**

> Ao lado dela, o custo estimado por resposta é a média, sobre as mesmas respostas, do que cada uma teria custado
> ao preço pago, então as duas se comparam uma a uma. Uma resposta reaproveitada conta só as próprias chamadas,
> como a do router. Mostra um traço quando não há resposta na janela, ou quando falta preço pago para algum
> stage.

**Uma nova última seção:**

> # Custo estimado
>
> O agente responde com modelos gratuitos primeiro, então a maior parte dos custos reais do painel mostra US$0. O
> custo estimado mostra, ao lado deles, quanto as mesmas chamadas de modelo teriam custado se cada uma tivesse
> rodado no modelo pago. Ele pega os tokens de entrada e de saída guardados de cada passo e os precifica pela
> entrada paga do stage que o passo chama: o stage route para `route`, `tools`, `assess` e `reformulate`, o stage
> answer para `answer` e `repair`, e o stage judge para `verify`. O preço é o que o arquivo de modelos lido pelo
> painel dá agora, o máximo que a entrada paga pode cobrar, então a estimativa tende a ficar alta, e uma resposta
> antiga é precificada pelo preço de hoje. A linha embaixo de cada estimativa diz esse preço.
>
> A estimativa é um número só das páginas. Ela nunca é gasto: nunca entra na tabela `budget_daily`, no medidor,
> no corte do pago ou no teto, e nada que a API roda a lê. Ela conta só as chamadas de modelo que um trace
> guardou, então um passo que o prazo do pedido cortou não soma nada.
>
> Ela precisa de um preço pago para cada um dos stages route, answer e judge. Quando falta um, ou o arquivo de
> modelos não pode ser lido, toda estimativa mostra um traço, com a linha "Sem estimativa: o arquivo de modelos
> não tem preço pago para todas as etapas." Um preço nunca é emprestado de outro stage, então uma estimativa
> mostrada sempre cobre toda chamada de modelo guardada.

### Part 4, `dashboard-trace-and-sources-en.md`

**"The header", first paragraph, its last sentence becomes:**

> Then come the total time, the total cost, the estimated cost, the language, the intent the router gave it, the
> corpus version the answer was made from and the first characters of the models config's version.

**"The header", a new item of the notes list, before "or that the request hit a bug" (D4):**

> - that the answer was reused from an earlier one, so the steps after the cache didn't run, with a link to the
>   earlier answer's trace while it is public,

**"The header", a new last paragraph:**

> The total cost is what the answer's model calls cost, as the trace stores it: US$0 when free models answered.
> The estimated cost is what the same calls would have cost had each run on the paid model: each stored step's
> tokens in and out at the price of the paid entry of its stage, from the models file the dashboard reads now. It
> is never money spent. It shows a dash, with a line saying why, when the models file has no paid price for every
> stage. A reused answer's estimate covers only its own calls, not those of the answer it reused.

**"Timeline", first paragraph, its last sentence becomes:**

> A row gives the step, its time, the model that ran it and its provider, or "no model call", the tokens in and
> out, and the cost; a row with a model also gives, under its cost, its estimate at the paid price, marked "est.".

**"Timeline", a new last paragraph:**

> A line under the timeline names the paid price the estimates use, per million tokens in and out, one pair per
> stage when the stages' prices differ, and says the estimate assumes no free model answered, so it is not money
> spent. Each row's estimate is rounded on its own and the header's once, so the rows can add up to a few
> millionths of a dollar more or less than the header.

**"Sources found", a new last paragraph (D4):**

> A reused answer searched nothing. Its section, "Sources of the reused answer", lists the passages its claims
> cite, read from the corpus, with a dash for both scores, since the earlier search's weren't kept.

### Part 4, `dashboard-trace-and-sources-pt.md`

**"O cabeçalho", primeiro parágrafo, a última frase passa a ser:**

> Depois vêm o tempo total, o custo total, o custo estimado, a língua, o intent que o router deu, a versão do
> corpus de que a resposta saiu e os primeiros caracteres da versão da config. dos modelos.

**"O cabeçalho", um novo item da lista de notas, antes de "ou que o pedido encontrou um bug" (D4):**

> - que a resposta foi reaproveitada de uma anterior, então os passos depois do cache não rodaram, com um link
>   para o trace da resposta anterior enquanto ele é público,

**"O cabeçalho", um novo último parágrafo:**

> O custo total é o que as chamadas de modelo da resposta custaram, como o trace guarda: US$0 quando modelos
> gratuitos responderam. O custo estimado é o que as mesmas chamadas teriam custado se cada uma tivesse rodado no
> modelo pago: os tokens de entrada e de saída de cada passo guardado ao preço da entrada paga do stage dele, no
> arquivo de modelos que o painel lê agora. Nunca é dinheiro gasto. Ele mostra um traço, com uma linha dizendo
> por quê, quando o arquivo de modelos não tem preço pago para todos os stages. A estimativa de uma resposta
> reaproveitada cobre só as chamadas dela, não as da resposta que ela reaproveitou.

**"Linha do tempo", primeiro parágrafo, a última frase passa a ser:**

> Uma linha dá o passo, o tempo dele, o modelo que o rodou e o provedor, ou "sem chamada de modelo", os tokens de
> entrada e de saída, e o custo; uma linha com modelo também dá, embaixo do custo, a estimativa dela ao preço
> pago, marcada "est.".

**"Linha do tempo", um novo último parágrafo:**

> Uma linha embaixo da linha do tempo dá o preço pago que as estimativas usam, por milhão de tokens de entrada e
> de saída, um par por stage quando os preços dos stages diferem, e diz que a estimativa supõe que nenhum modelo
> gratuito respondeu, então não é dinheiro gasto. A estimativa de cada linha é arredondada sozinha e a do
> cabeçalho uma vez só, então as linhas podem somar alguns milionésimos de dólar a mais ou a menos que o
> cabeçalho.

**"Fontes encontradas", um novo último parágrafo (D4):**

> Uma resposta reaproveitada não buscou nada. A seção dela, "Fontes da resposta reaproveitada", lista os trechos
> que as claims dela citam, lidos do corpus, com um traço nos dois scores, já que os da busca anterior não foram
> guardados.

### Part 1, `reading-the-dashboard` (D2)

**EN, "Where the data comes from", the Trace bullet becomes:**

> - **Trace:** one public trace and its spans, the models file for the estimated cost's price, and the corpus
>   chunks and documents a tool returned or a reused answer cites.

**PT, "De onde vêm os dados", o item Trace passa a ser:**

> - **Trace:** um trace público e seus spans, o arquivo de modelos para o preço do custo estimado, e os chunks e
>   documentos do corpus que uma ferramenta devolveu ou que uma resposta reaproveitada cita.

## Alt texts and captions

Drafts the owner approves with the figures (zorzo-site `figures.yaml`); each file's header comment adds F02-T53.
The captions not listed stay.

- `overview-status`, section "Today's budget" / "Orçamento de hoje":
  - alt EN: "The right column of the dashboard overview: the status panel with the mode, the uptime over 30 days
    and the providers, the active chain with each stage's models in fallback order and the paid entry last, and
    the budget gauge with the paid cutoff marked, the average and the estimated cost per answer, and a line naming
    the paid price the estimate uses."
  - alt PT: "A coluna da direita da visão geral do painel: o painel de status com o modo, o uptime de 30 dias e os
    provedores, a cadeia ativa com os modelos de cada stage em ordem de fallback e a entrada paga por último, e o
    medidor de orçamento com o corte do pago marcado, o custo médio e o custo estimado por resposta, e uma linha
    com o preço pago que a estimativa usa."
- `daily-spending`, section "Daily spending" / "Gasto diário":
  - alt EN: "The daily spending chart on a phone: one column per day of the last 14, in US dollars, under the
    dashed line of the daily cap, each day's spending as a small filled column and its estimated cost at the paid
    price as a taller outlined column, with a legend naming both, the cap's value in the panel's corner and a line
    naming the price the estimate uses."
  - alt PT: "O gráfico de gasto diário no celular: uma coluna por dia dos últimos 14, em dólares, sob a linha
    tracejada do teto diário, o gasto de cada dia como uma coluna cheia pequena e o custo estimado ao preço pago
    como uma coluna só com contorno, mais alta, com uma legenda que nomeia os dois, o valor do teto no canto do
    painel e uma linha com o preço que a estimativa usa."
  - caption EN / PT: "The daily spending against the cap, with the estimated cost outlined. Example data from a
    local test database, not the live site." / "O gasto diário contra o teto, com o custo estimado em contorno.
    Dados de exemplo de um banco de teste local, não do site no ar."
- `trace-header-claims`, section "Claims":
  - alt EN: "The top of a trace page on a phone: the header with the outcome, question, total time, total cost,
    estimated cost, language, intent and corpus version, then the claims with their verdicts and the numbers of
    the sources they cite."
  - alt PT: "O topo de uma página de trace no celular: o cabeçalho com o resultado, a pergunta, o tempo total, o
    custo total, o custo estimado, a língua, o intent e a versão do corpus, e depois as claims com seus vereditos
    e os números das fontes que citam."
- `trace-timeline`, section "Timeline" / "Linha do tempo":
  - alt EN: "The timeline of the same trace on a phone: one row per step with its bar on the total time, its
    time, its model and provider or no model call, tokens and cost, each model row with its estimate marked est.,
    the answer step marked fallback with its reason, and a line under it naming the paid price the estimate uses."
  - alt PT: "A linha do tempo do mesmo trace no celular: uma linha por passo com sua barra sobre o tempo total, o
    tempo, o modelo e o provedor ou nenhuma chamada de modelo, os tokens e o custo, cada linha com modelo com sua
    estimativa marcada est., o passo answer marcado como fallback com o motivo, e uma linha embaixo com o preço
    pago que a estimativa usa."

## Edge, failure and partial cases

| Case | Result |
| --- | --- |
| A post goes over `CONTEXT_MAX_TOKENS` | Not expected (about 900 tokens of room each); if it does, the implementer proposes a trim to the owner, who reads it before it lands |
| The pair check fails (the languages' blocks differ) | The structure is fixed to match; the approved words don't change |
| A case that found its source on the base loses it on the final | The case, its ranks and a rewording go to the owner; the eval set never changes to pass |
| A language's MRR drops by more than 0.05 | Examined case by case in `eval-run.md`; the owner accepts it or a rewording is proposed |
| The local embedder times out on a fresh ingest (F05-T12) | The candidate database gets the local corpus rows first, so unchanged chunks are copied by hash, as F05-T12 did |
| `figures.mjs` fails (a panel missing, a crop wider than 360 CSS px) | The implementer fixes the staging without hiding any estimate element, or escalates if a crop rule must change |
| A built figure goes over `FIGURE_MAX_BYTES` (150 KiB WebP) | Escalated to the owner; no staging hides the estimate to fit |
| The palette reduction blurs the outline or "est." | That figure stays full colour, named in `capture.md` |
| The dashboard and the seed read different models files | Not allowed by the commands: both take `config/models.yaml`, so the chain and the price line show |
| `--paid-share` with a file lacking a paid price for a stage | Exit 2, nothing written |
| `--paid-share` below 0 or above 1, or not a number | Usage error, exit 2 |
| `--paid-share 0` | Every row 0: the outlines alone, the gauge empty |
| The seed without `--paid-share` | Exactly today's rows and oracle (a test holds it) |
| The day without a `budget_daily` row | Stays without one; its outline shows alone |
| The owner rejects the capture's look | Another share is captured with the owner's choice; no code change |
| `main` moves before the retrieval check | The base candidate is the branch's parent commit at the time of the check, named in `eval-run.md` |
| The corpus job isn't live at merge (F05-T05) | The first production ingest runs the pre-release run and activates only if it passes; `eval-run.md` says which applies |

## Files and interfaces

zorzo-api:
- `domains/zorzo/src/domain_zorzo/corpus/dashboard-overview-status-{en,pt}.md`,
  `dashboard-trace-and-sources-{en,pt}.md`, and `reading-the-dashboard-{en,pt}.md` (its Trace bullet): the text above, `updated`.
- `tools/browser-check/seed.py` (D3): `--paid-share` (float, 0 to 1); after `seed_trace`, the budget rows and
  `ledger.budget` set from the day estimates; the refusal without a paid price for every stage; the docstring and
  usage.
- `tools/browser-check/figures.mjs`: only its header comment (the seed's `--paid-share 0.25` for the figures).
- `tests/dashboard/test_browser_check_seed.py` (D3): "with a paid share, each day's spending is that share of
  its estimate" (`config/models.yaml`, 0.25: each row equals the expected file's `estimated` × 0.25 rounded half
  up, the empty day has no row, the expected `spend` equals the rows), "a paid share needs a paid price for every
  stage" (`models.local.yaml`, exit 2, no row written), "a paid share outside 0 to 1 is refused" (exit 2).
- This folder: `eval-run.md` (AC3), `capture.md` (AC2: commands, sizes, the owner's verdict).
- `task.md`: Status and AC3's rewording (plan commit), the boxes in the PR.

zorzo-site:
- `src/content/figures/dashboard-overview-status/`: `overview-status-{en,pt}.png`, `daily-spending-{en,pt}.png`,
  `figures.yaml` (header comment, alt texts, the daily spending's caption).
- `src/content/figures/dashboard-trace-and-sources/`: `trace-header-claims-{en,pt}.png`,
  `trace-timeline-{en,pt}.png`, `figures.yaml` (header comment, alt texts).

## Existing tests that change

None. The seed's existing tests run without `--paid-share` and keep their assertions; the corpus tests run on the
new text unchanged; the browser check (`check.mjs`, `values.mjs`) runs in its own setup, without the flag, and is
run once to confirm (its summary in `capture.md`).

## Data change

None in a real database. A new corpus version exists only as local candidates, never activated; in production it
is the first ingest after merge.

## Commits

zorzo-api, branch `feature/f02-t53-dashboard-posts-estimated-cost`; each commit passes the tests of the files it
touches:

1. `docs: plan the dashboard posts showing the estimated cost (F02-T53)` (this plan, `task.md`).
2. `feat: let the figures' seed derive the spending from the estimate` (`seed.py`, `figures.mjs`'s comment, the
   seed tests).
3. `docs: explain the estimated cost in the dashboard posts (F02-T53)` (the corpus posts).
4. `docs: record the retrieval check and the figures' capture (F02-T53)` (`eval-run.md`, `capture.md`).

zorzo-site, same branch name: `docs: show the estimated cost in the dashboard posts' figures (F02-T53)`.

The zorzo-api PR ticks AC1 to AC3 and sets Status "done".

## Documents updated

None. No LLD or HLD rule changes: the estimate's rule is F02-T51's (`docs/lld.md` section 8, "Estimated cost"),
which the posts follow, and no LLD or HLD section records the seed, the figures or the posts' text. zorzo-site's
LLD "7. Blog", *Figures*, already allows the figures as they are. `task.md`: Status "in progress", and AC3 reworded (D1).
