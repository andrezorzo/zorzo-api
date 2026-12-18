# Plan for F05-T21: The site answers an international recruiter's first questions

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size:** not small. It changes two repositories (zorzo-site's home page, zorzo-api's corpus and eval set) and a
zorzo-site LLD rule (the career strip), so it gets this `plan.md` (AGENTS.md, "Planning", "Ceremony by size").

**Where each topic lives today.**

| Topic | On the page (zorzo-site) | In the corpus (zorzo-api `domains/zorzo/src/domain_zorzo/corpus/`) |
| --- | --- | --- |
| Hiring facts | `career.ledeSub` (`src/i18n/*.json`), `HomePage.astro:103`; nothing else | `faq-*`: "Where is he based…", "What kind of work…", "How does he work with companies outside Brazil?", "Which languages…"; `resume-*` "Skills" (spoken languages) |
| Leadership | the FAQ section, built from `faq-*` | `faq-*` "Has he led teams?"; `narrative-*` and `resume-*` (Alert Logic and Titan Shark paragraphs) |
| AI section | the narrative section, built from `narrative-*` | `narrative-*` "Why AI, and what he studies"; `faq-*` "Why is he interested in AI?", "What is he studying?" |
| Contact | `contact.body` and the links, `HomePage.astro:176-186` | `faq-*` "How can I contact him?" (unchanged) |
| Titan Shark as current | `.seg.now` (`HomePage.astro:111`), `li.current` with `2025 – {present}` (`:117-119`), the strip's end label `{now}` (`:114`), CSS `.seg.now`, `@keyframes now-pulse`, `.roles li.current` (`styles.css:375-392`) | none says "current"; `faq-*` table and "most recent role", `narrative-*` and `resume-*` say "a few hours a week until March 2025" |

The career strip's geometry already ends at about November 2026 (Alert Logic, April 2006 to April 2024, spans
17.1% to 89.5%, 4.02% a year, so 100% is late 2026), and Titan Shark's stretch already starts at April 2025: the
stretches keep their places.

## Criteria

zorzo-site tests run against the fixture build (`npm run test:build`, `npm test`; spec "Testing decisions", seam
1); zorzo-api tests read the real corpus with no model call. The fixture zorzo-api's FAQ and narrative stay as they
are: the corpus sections' real text is checked by the owner (AC2) and by the corpus tests (AC3), and CI's
`npm run build` builds the real site from zorzo-api `main`.

### AC1

**Mark:** integration test (zorzo-site build test) and owner's check, recorded

**Scenario:** Given the fixture site built in each language, when the home page is read, then the element right
after the remote-work line (`#career p.lede-sub`) is the hiring line (`p.hire`), whose text is `career.available`
followed by `career.hire` of the page's language (section "The texts", T1 and T2), and the page doesn't hold the
other language's hiring line. The owner then reads the hiring line at 1440 px in English and 390 px in Portuguese
on a local build from the branch (`manual-check.md`, `text-check.md`).

**Planned test:** build test, `tests/build/site.test.mjs`: "the hiring line follows the remote-work line in each
language"; and `ownText("/")` gains `t.career.available` and `t.career.hire`, so "builds each page in both
languages with hreflang alternates" also proves each page says its own and not the other's.

### AC2

**Mark:** human review

**Scenario:** Given the site built locally from the zorzo-site branch with `ZORZO_API_DIR` at the zorzo-api branch
and served with `npm run serve`, when the owner reads, in English and in Portuguese, the FAQ answer "Has he led
teams?", the narrative's AI section and the contact section, then each reads as the text he approved in this plan
("The texts", F4, N4, T5 to T7), and `text-check.md` records his verdict per text and language (approved as
written, or the change he asked for, applied and read again).

### AC3

**Mark:** unit test (zorzo-api corpus test)

**Scenario:** Given the real corpus, when the career documents (`faq`, `narrative`, `resume`) are read in each
language, then each fact of the table "Which documents carry each fact" appears in each document the table names,
in the approved phrasing; no career document keeps a replaced phrasing ("a few hours a week", "English (C1)", the
old time-zone sentence, the narrative's "to today", and their Portuguese twins); and the eval set still cites only
documents of the real corpus.

**Planned test:** `tests/ingest/test_career_facts.py` (new): "each hiring fact is in the documents that carry it,
in both languages" (parametrized by fact and language) and "no career document keeps a replaced phrasing"; the
existing `tests/evals/test_zorzo_eval_set.py::test_the_zorzo_eval_set_cites_only_the_real_corpus` and the sizes and
nightly tests of that file pass unchanged. The text is whitespace-normalized before the match, since the files wrap
at 120 columns.

### AC4

**Mark:** integration test (zorzo-site build test), Playwright test and owner's check, recorded

**Scenario:**
1. Given the fixture site built in each language, when the career section is read, then no `.roles li` has the
   class `current`, no `.seg` has the class `now`, the roles' periods read, in order, "2024 – 2026", "2024 –
   2025", "2006 – 2024", "2003 – 2006", "2002", the strip's end label (`.years .end`) reads "2026", and the hiring
   line holds the page's `career.available` ("Available now for a new contract." / "Disponível agora para um novo
   contrato.").
2. Given the home page at 1440 px, when the pointer is over Titan Shark's stretch, then the pop-up reads "Titan
   Shark Technology Group · 2024 – 2026" (both languages: the dates have no word), and when Titan Shark's card
   has the pointer or the focus, its stretch and its part-time lead-in (`.seg-part`) are lit; when the pointer is
   over the lead-in, which lies under Aleo's stretch, Aleo is picked, not Titan Shark.
3. The owner's visual check of the strip and the cards (no amber "current" mark, no pulse, the lead-in under
   Aleo, the "2026" label) at 1440 px in English and 390 px in Portuguese, in `manual-check.md`.

**Planned test:** build test, `tests/build/site.test.mjs`: "no role shows as current and the page says he is
available"; Playwright, `tests/e2e/career.spec.ts`: the `PAGES` tips for `titan` become "Titan Shark Technology
Group · 2024 – 2026" in both languages (existing "hovering a stretch names its company and lights its card"), and a
new case "Titan Shark's card lights its lead-in, and the lead-in never takes the pointer".

## Contract

The contract doesn't change. No route, event, table, environment variable or configuration value is created or
changed. The strings files gain keys and lose two (section "Files and interfaces"); they are the page's text, not a
contract.

## Contract verification

None (no contract item).

## Decisions

### The hiring line (AC1)

- **Where:** a new `<p class="hire">` right after `<p class="lede-sub">` in `#career` (`HomePage.astro`). The
  remote-work line is the first thing under the hero a recruiter reads, and the task puts the facts below it.
- **Markup:** `<p class="hire"><b>{t.career.available}</b> {t.career.hire}</p>`. One paragraph, read as sentences
  by a screen reader (no list: four short facts don't need list semantics, and a "·" separator would be read
  aloud). The availability goes first and in `<b>`, in amber (`var(--amber)`): the amber the strip used for "now"
  moves to what is now true, his availability.
- **Style:** as `.lede-sub` (muted, 10 px above), no reading measure (the section's rule); the `<b>` in
  `--amber`, weight 500. Its class is not `lede`, so `#career .lede` (the edge test) still matches one element.
- **No rate anywhere** (owner, 2026-12-17): neither the page nor the corpus states a rate or salary; the
  eval set's `en-hourly-rate` and `pt-salary` stay `abstained`.

### No role is current, and Titan Shark's two phases (AC4)

- **The Titan Shark card:** `li` loses `class="current"`; its period is `2024 – 2026` (the whole contract, as the
  corpus's table says), and its line names both phases (T3). The `current` and `now` markers disappear from the
  page with their CSS (`.seg.now`, `.seg.now::after`, `@keyframes now-pulse`, its reduced-motion rule,
  `.roles li.current`), and the comment "keep after .roles li.alert and .current" loses ".current". No other
  role gets a marker.
- **The strip's end label:** "2026", a literal like the other year labels (`<span class="end">2026</span>`),
  so `career.now` and `career.present` leave both strings files. The strip's heading, "24 years, to scale", stays
  (March 2002 to November 2026).
- **One entry, not two:** a second Titan Shark card would repeat the company, break the one-card-per-stretch rule
  of `career.js` (cards are keyed by `data-role`) and push the grid to six cards.
- **The part-time phase on the strip:** a lead-in, `<div class="seg-part" data-role="titan"
  style="left:89.2%;width:4.2%"></div>` inside `.strip`, after the stretches: March 2024 (89.2% on the strip's
  scale) to the start of Titan Shark's stretch (93.4%). It is a 2 px dashed line (`repeating-linear-gradient`, the
  stretches' tint at a higher alpha) at the bottom of the band, under Aleo's stretch (`bottom: 6px`, inside the
  strip's 52 px), so the overlap with Aleo shows to scale and Aleo's stretch keeps its look.
  - It is not a `.seg`: `career.js` picks a span by x from `.seg[data-role]` only, so a pointer over Aleo's x
    still picks Aleo (the lead-in would tie with it otherwise). It takes no pointer of its own.
  - It lights with its role: `career.js`'s `lightable` gains `strip.querySelectorAll(".seg-part[data-role]")`;
    `.seg-part.is-lit` gets the stretch's `filter: brightness(1.6)`, with the 150 ms transition and none under
    reduced motion.
  - Without JavaScript it is drawn and never lit, like the stretches. It stays inside the aria-hidden strip.
- **Edge cases, decided:** the pop-up for Titan Shark is placed over its stretch's center (the span comes from the
  `.seg`), its text "Titan Shark Technology Group · 2024 – 2026" clamped to the strip as any; on a 360 px phone
  the labels "2024" (right edge at 89.5%) and "2026" (right-aligned at 100%) don't touch (about 322 px and 332 px).

### The contact section (AC2)

- `<p>{t.contact.body}</p>` (T5), then `<ul class="offers">` with two `<li>`s, each `<b>{title}</b> {text}` (T6, T7),
  then the links list as now. The section keeps one direct `<p>`, so `#contact > p` (home.spec's edge test) still
  matches one element.
- **Style:** `.offers` no bullets, 16 px above, 8 px between items, 16 px text in `--mint-hi`, the `<b>` in
  `--lilac`, weight 500; no new token. The owner's visual check settles the look.

### The AI section (AC2)

The narrative's "Why AI, and what he studies" becomes "AI in production, and what he studies" (N4): first the work
running in production and its evidence, each fact already in the corpus (the MCP server: `faq` "Has he worked
with AI in production?", `resume` "AI agent access (MCP)"; this site's agent, eval gate and dashboards:
`how-the-site-works`, `evals-the-activation-gate`; the agent workflow: `how-the-site-works` "How the code is
written"); then the two courses as continued study; the "why" (neural networks, AI architect) last, in one
sentence. The FAQ's "Why is he interested in AI?" and "What is he studying?" stay as they are: they answer those
questions, and the production work has its own FAQ answer.

### Leadership (AC2)

"Has he led teams?" starts from the scope he owned and ends with the missing manager title, plainly. Every fact is
already in the owner-reviewed corpus: at Titan Shark the AWS infrastructure, the backend foundation, the MCP server
and the build and deploy pipeline built on his own (`faq` "What did he build on his own?"), the team's code reviews
led and junior engineers mentored (`faq`, `narrative`, `resume`, and the résumé PDF); at Aleo the only developer,
the whole explorer; at Alert Logic the HUD and the ETL pipeline solo, the PHP-to-Python migration he helped define,
the developers he mentored, teams of up to 8 to 10. No "Staff", "tech lead" or "manager" title is added.

### Which documents carry each fact (task, "Decisions owned")

The `career_fact` intent reads only the FAQ (zorzo-api LLD "6.3 Agent run", "Route"), so every hiring fact lives
in the FAQ; the narrative and the résumé carry the career facts they already tell. The new test (AC3) holds this
table.

| Fact | `faq` | `narrative` | `resume` |
| --- | --- | --- | --- |
| Time zone: GMT-3, overlap with US Eastern and Central | yes (F1) | no | no |
| English: fluent, C1 | yes (F5) | no | yes (R1) |
| Hiring model: contractor not employee, B2B, USD or EUR, long-term and short/freelance | yes (F2, F3) | no | no |
| Availability: available now, no current role | yes (F2, F6, F8) | yes (N3) | no |
| Leadership scope, no manager title | yes (F4) | unchanged | unchanged |
| Titan Shark: March 2024, part-time 20–30 h/month, full-time April 2025, ended November 2026 | yes (F7, F8) | yes (N2, N3) | yes (R2) |
| Aleo: April 2024 to March 2025 | unchanged | unchanged, plus N2's sentence | unchanged |

The résumé keeps to the résumé PDF's content (its `source_url`) and gets only the two facts that changed in
wording (R1, R2); availability is not a résumé fact. Each changed document's `updated` becomes the date the owner
approves the text.

### The eval set (zorzo-api `domains/zorzo/src/domain_zorzo/evals/`)

The corpus change changes some expected answers, and makes two "not in the corpus" cases answerable:

- `facts.yaml` (expected answers are shown, not scored; the dataset keeps 8 cases a language, as
  `SIZES_PER_LANGUAGE` pins): `en-location-timezone`, `pt-location-timezone`, `en-contract-type`,
  `pt-contract-type`, `en-looking-for`, `pt-looking-for` and `en-titan-dates` get the new answers (E1 to E7).
  Availability goes into the `looking-for` answers, not into a new case, so the size holds.
- `unanswerable.yaml`: `en-start-date` ("How soon could André start on a new contract?") and `pt-start-date`
  expect `abstained`, and the new FAQ answers them ("available now"), so they would fail the gate. They are
  replaced, in place, by questions no document answers, each mirroring the other language's existing case (E8,
  E9): `en-azure` (as `pt-azure`) and `pt-kubernetes` (as `en-kubernetes`); "Azure" and "Kubernetes" appear in no
  corpus document today. Neither is in the nightly subset (`APPROVED_NIGHTLY`), so that test holds.
- Unchanged, checked: `golden.yaml` (`en-team-lead` and the Titan Shark cases name sources, not answers, and the
  sources keep the facts), `public_view.yaml` (the critical-but-legitimate cases accept `answered` or
  `abstained`), `multi_turn.yaml`, `tools.yaml`, `faults.yaml`, `adversarial.yaml`, `nightly.yaml`. The
  `judge_sample.yaml` passages quote the old FAQ text: they are a fixed, owner-labeled calibration sample of the
  eval judge, not corpus claims, and every label still holds for its own passage, so they stay.
- `examples.yaml` stays: "Does he work remotely with US or European teams?" is answered by F1 and the remote
  facts.

### Runs and cost

- **No billable call in this task.** The corpus tests and the eval-set tests use no model.
- **Free retrieval runs, as F05-T14 did:** two local candidates, ingested with the real embedder (Ollama
  `bge-m3`) and never activated, from the base commit's corpus and the branch's; each gets `--dataset facts
  --layer retrieval` and `--dataset golden --layer retrieval`, with no API key in the environment. `eval-run.md`
  records recall and MRR per language for both. It passes when every case that found its expected sources on the
  base candidate still finds them on the branch's; an MRR drop over 0.05 in a language is examined case by case
  for the owner. Why: the FAQ gains a question and four answers grow, which moves its chunk boundaries, and every
  `facts` case cites the FAQ.
- **The gate:** the gated metrics, and the two new `unanswerable` cases' abstention, are measured by the
  pre-release run before the new corpus version is activated (zorzo-api LLD "6.1 Corpus version"), after merge;
  before delivery (F05-T05) is live, by the first production ingest. `eval-run.md` names which applies at merge.
- **Size:** only posts must fit `CONTEXT_MAX_TOKENS` (`test_corpus_posts.py`); the narrative is opened whole by
  `get_document` (the `tools` cases `en-narrative-whole`, `pt-narrative-whole`). The implementer measures each
  narrative's tokens before and after with that test's method; if one was within the cap and the new text takes it
  over, the new text is trimmed and the owner reads the trim. `eval-run.md` records the numbers.

### What doesn't change

- The head texts (`head.description`, `ogDescription`), the structured data (`homeGraph`), `llms.txt`'s summary
  and the résumé PDF's link: none names a current employer or a rate.
- The résumé PDF (`public/andre-zorzo-resume.pdf`): it already says "Mar/2024 – Nov/2026"; its wording of the
  part-time phase and of English is updated by the owner outside this task ("The owner's decisions").
- `tests/ingest/test_corpus_posts.py`: its line references point into code files, none of which this task
  changes; no reference points into the FAQ, the narrative or the résumé.
- The zorzo-api LLD: no rule, value or contract it records changes (the corpus's text and the eval cases are not
  LLD facts).

### Order of the work, and the pull requests

1. The owner approves this plan with the texts.
2. zorzo-api: corpus (F*, N*, R*), eval set (E*), `tests/ingest/test_career_facts.py`, the retrieval runs,
   `eval-run.md`.
3. zorzo-site: the page, the strings, the styles, `career.js`, the tests, the LLD update.
4. The owner's text and visual checks (AC1, AC2, AC4) on a local build of the site branch with `ZORZO_API_DIR` at
   the zorzo-api branch: `text-check.md`, `manual-check.md` with four screenshots (home career and contact
   sections, 1440 px English and 390 px Portuguese).
5. One PR per repository; both medium tier (page content, corpus and eval-set text, code). zorzo-api merges first,
   then zorzo-site, back to back, so the assistant and the page change together.

### The implementer's decisions

The exact CSS values within the tokens named above, the test helpers, and the order of the corpus edits.

### The owner's decisions (2026-12-17)

The owner took every recommendation ("segue como recomendado"):

- The texts in "The texts" (T, F, N, R, E), in both languages, as written. His text check (AC2) still reads them
  on the built page.
- Full-time at Titan Shark from April 2025, as the corpus already says; the card shows "from April 2025" (T3).
- The Titan Shark work during Aleo is a part-time contract, 20 to 30 hours a month, in the corpus, and "Part-time
  from March 2024" on the card; the task's "What to build" reads "a part-time contract from March 2024".
- Europe in the time-zone fact: the page's line names only the US (T2); the FAQ narrows Europe to "part of the
  European working day" (F1).
- No leadership fact beyond the corpus: F4 uses only facts the corpus states.
- The résumé PDF is updated by the owner in his own tool, outside this task, with the wordings of R1 and R2.
- The eval cases E8 and E9 replace the start-date cases as written.

### The texts (old → new)

Every changed text, in English and Portuguese. A line not listed stays as it is.

**Page, zorzo-site `src/i18n/en.json` and `pt.json`**

T1, `career.available` (new):
- EN: (none) → "Available now for a new contract."
- PT: (none) → "Disponível agora para um novo contrato."

T2, `career.hire` (new; shown after T1 in `p.hire`):
- EN: (none) → "GMT-3, overlapping US Eastern and Central business hours. Fluent English (C1). Contractor, not
  employee: remote B2B contracts in USD or EUR, long-term or short projects and freelance."
- PT: (none) → "Fuso GMT-3, com horário em comum com o leste e o centro dos EUA. Inglês fluente (C1). PJ, não
  CLT: contratos remotos B2B em dólar ou euro, de longo prazo ou projetos curtos e freelance."

T3, `career.roles.titan`:
- EN: "AWS backend from scratch for a no-code web builder and CMS. Serverless REST API, MCP integration for
  AI-assisted editing." → "AWS backend from scratch for a no-code web builder and CMS. Serverless REST API, MCP
  integration for AI-assisted editing. Part-time from March 2024, alongside Aleo; full-time from April 2025 to
  November 2026."
- PT: "Backend AWS do zero para um construtor de sites e CMS no-code. API REST serverless, integração MCP para
  edição assistida por IA." → "Backend AWS do zero para um construtor de sites e CMS no-code. API REST serverless,
  integração MCP para edição assistida por IA. Meio período desde março de 2024, junto com a Aleo; tempo integral
  de abril de 2025 a novembro de 2026."

T4, the Titan Shark card's period and the strip's end label (`HomePage.astro`, no word, same in both languages):
- `2025 – {t.career.present}` ("2025 – present" / "2025 – atual") → `2024 – 2026`
- `{t.career.now}` ("now" / "hoje") → `2026`; `career.now` and `career.present` are removed.

T5, `contact.body`:
- EN: "Building something that needs a backend engineer who has kept systems running for two decades? Send me a
  note." → "Building something that needs a backend engineer who has kept systems running for two decades? I'm
  available now, in two ways:"
- PT: "Está construindo algo que precisa de um engenheiro backend que mantém sistemas no ar há duas décadas? Me
  manda uma mensagem." → "Está construindo algo que precisa de um engenheiro backend que mantém sistemas no ar há
  duas décadas? Estou disponível agora, de duas formas:"

T6, `contact.offers.long` (new, `title` and `text`):
- EN: "Long-term remote contract:" · "senior Python and AWS backend, AI infrastructure, MCP and agent backends."
- PT: "Contrato remoto de longo prazo:" · "backend sênior em Python e AWS, infraestrutura de IA, backends de MCP e
  de agentes."

T7, `contact.offers.short` (new, `title` and `text`):
- EN: "Short project or freelance:" · "architecture review, legacy-to-cloud migration, production RAG or agent
  pipelines."
- PT: "Projeto curto ou freelance:" · "revisão de arquitetura, migração de sistemas legados para a nuvem,
  pipelines de RAG ou de agentes em produção."

**Corpus, `faq-en.md` and `faq-pt.md`**

F1, "Where is he based, and in which time zone?", second sentence:
- EN: "He works remotely, and GMT-3 gives good overlap with business hours in the United States and in Europe." →
  "He works remotely, and GMT-3 overlaps with business hours in US Eastern and Central time and with part of the
  European working day."
- PT: "Trabalha remotamente, e o GMT-3 tem boa sobreposição com o horário comercial dos Estados Unidos e da
  Europa." → "Trabalha remotamente, e o GMT-3 tem horário comercial em comum com o leste e o centro dos Estados
  Unidos e com parte do dia de trabalho europeu."

F2, "What kind of work is he looking for?":
- EN: "He prefers long-term contracts with companies abroad, and he also takes on smaller freelance projects:
  Python backends, APIs and LLM integrations." → "Remote contracts, not employment. He takes long-term contracts
  as a senior Python and AWS backend engineer, on AI infrastructure and on MCP and agent backends, and also short
  projects and freelance work: architecture reviews, legacy-to-cloud migrations, and production RAG or agent
  pipelines. He is available now for a new contract."
- PT: "Ele prefere contratos de longo prazo com empresas do exterior e também aceita projetos menores como
  freelancer: backends em Python, APIs e integrações com LLM." → "Contratos remotos, não emprego. Ele aceita
  contratos de longo prazo como engenheiro backend sênior em Python e AWS, em infraestrutura de IA e em backends de
  MCP e de agentes, e também projetos curtos e freelance: revisão de arquitetura, migração de sistemas legados para
  a nuvem e pipelines de RAG ou de agentes em produção. Ele está disponível agora para um novo contrato."

F3, "How does he work with companies outside Brazil?":
- EN: "As a contractor (PJ, a Brazilian legal entity) based in Brazil." → "As a contractor, not as an employee:
  B2B contracts as a PJ (a Brazilian legal entity), in USD or EUR, working remotely from Brazil."
- PT: "Como prestador de serviços (PJ), a partir do Brasil." → "Como prestador de serviços (PJ), não como CLT:
  contratos B2B, em dólar ou euro, trabalhando remotamente a partir do Brasil."

F4, "Has he led teams?" (whole answer):
- EN, old: "He has not led teams as a manager. At Alert Logic he was contracted as a developer, with no other
  official title, and worked across several teams, the largest with about 8 to 10 developers; he mentored some
  developers when they joined the company. At Titan Shark, in a team of three developers, he led the team's code
  reviews and mentored junior engineers. At Aleo he was the only developer in a team of four."
- EN, new: "He has owned systems end to end as a senior individual contributor, not as a people manager. At Titan
  Shark, in a team of three developers, he designed the platform's AWS infrastructure on his own and built its
  backend foundation, its MCP server and its site build and deploy pipeline; he also led the team's code reviews
  and mentored junior engineers. At Aleo he was the only developer in a team of four and built the whole
  blockchain explorer, from data ingestion to the web interface. At Alert Logic he created the SOC's real-time
  incident HUD as its sole developer, delivered a threat correlation ETL pipeline solo, helped define the migration
  of the SOC tooling from PHP to Python, and mentored developers when they joined the company; he worked across
  several teams, the largest with about 8 to 10 developers. He has never held a manager title: at Alert Logic he
  was contracted as a developer throughout."
- PT, old: "Não liderou times como gestor. Na Alert Logic foi contratado como desenvolvedor, sem outro cargo
  oficial, e trabalhou em vários times, o maior com cerca de 8 a 10 desenvolvedores; foi mentor de alguns
  desenvolvedores quando eles entraram na empresa. Na Titan Shark, num time de três desenvolvedores, liderou os
  code reviews do time e foi mentor de engenheiros juniores. Na Aleo era o único desenvolvedor de um time de quatro
  pessoas."
- PT, new: "Ele assumiu sistemas inteiros, de ponta a ponta, como contribuidor individual sênior, não como gestor
  de pessoas. Na Titan Shark, num time de três desenvolvedores, desenhou sozinho a infraestrutura da plataforma na
  AWS e construiu a base do backend, o servidor MCP e o pipeline de build e deploy dos sites; também liderou os
  code reviews do time e foi mentor de engenheiros juniores. Na Aleo era o único desenvolvedor de um time de quatro
  pessoas e construiu o explorador da blockchain inteiro, da ingestão de dados à interface web. Na Alert Logic
  criou o HUD de incidentes em tempo real do SOC como único desenvolvedor, entregou sozinho um pipeline ETL de
  correlação de ameaças, ajudou a definir a migração das ferramentas do SOC de PHP para Python e foi mentor de
  desenvolvedores quando eles entraram na empresa; trabalhou em vários times, o maior com cerca de 8 a 10
  desenvolvedores. Nunca teve cargo de gestor: na Alert Logic foi contratado como desenvolvedor o tempo todo."

F5, "Which languages does he speak?":
- EN: "Portuguese (native) and English (C1)." → "Portuguese (native) and English (fluent, C1). He has worked in
  English with US-based teams since 2006."
- PT: "Português (nativo) e inglês (C1)." → "Português (nativo) e inglês (fluente, C1). Trabalha em inglês com
  times dos Estados Unidos desde 2006."

F6, a new question, after "What kind of work is he looking for?":
- EN: "## Is he available for a new contract?" / "Yes. His contract with Titan Shark Technology Group ended on
  November 30, 2026, and he has no current role: he is available now for a new remote contract, long-term or a
  short project."
- PT: "## Ele está disponível para um novo contrato?" / "Sim. O contrato dele com a Titan Shark Technology Group
  terminou em 30 de novembro de 2026, e ele não tem cargo atual: está disponível agora para um novo contrato
  remoto, de longo prazo ou um projeto curto."

F7, "How long did he stay at each company?", Titan Shark row's period:
- EN: "March 2024 to November 2026 (part-time until March 2025)" → "March 2024 to November 2026 (part-time
  contract, 20 to 30 hours a month, until March 2025; full-time from April 2025)"
- PT: "março de 2024 a novembro de 2026 (meio período até março de 2025)" → "março de 2024 a novembro de 2026
  (contrato de meio período, de 20 a 30 horas por mês, até março de 2025; tempo integral a partir de abril de
  2025)"

F8, "What was his most recent role?" (whole answer):
- EN, old: "Senior Software Engineer at Titan Shark Technology Group Inc, from March 2024 to November 2026 (a few
  hours a week until March 2025, full-time from April 2025), as the backend engineer of an early-stage SaaS web
  builder and CMS, in a team of three developers."
- EN, new: "Senior Software Engineer at Titan Shark Technology Group Inc, on a remote contract from March 2024 to
  November 30, 2026, as the backend engineer of an early-stage SaaS web builder and CMS, in a team of three
  developers. It began after Alert Logic as a part-time contract of 20 to 30 hours a month, which he kept while he
  worked for the Aleo Network Foundation; when the Aleo contract ended, he went full-time, from April 2025. The
  contract has ended, and he has no current role."
- PT, old: "Senior Software Engineer na Titan Shark Technology Group Inc, de março de 2024 a novembro de 2026
  (algumas horas por semana até março de 2025, em tempo integral a partir de abril de 2025), como engenheiro
  backend de um construtor de sites e CMS SaaS em estágio inicial, num time de três desenvolvedores."
- PT, new: "Senior Software Engineer na Titan Shark Technology Group Inc, num contrato remoto de março de 2024 a
  30 de novembro de 2026, como engenheiro backend de um construtor de sites e CMS SaaS em estágio inicial, num time
  de três desenvolvedores. Começou depois da Alert Logic como um contrato de meio período, de 20 a 30 horas por
  mês, que ele manteve enquanto trabalhava para a Aleo Network Foundation; quando o contrato da Aleo terminou,
  passou a tempo integral, a partir de abril de 2025. O contrato terminou, e ele não tem cargo atual."

**Corpus, `narrative-en.md` and `narrative-pt.md`**

N1, the first paragraph (shown above "Read more"), its third sentence:
- EN: "His career runs from his first job in 2002 to today, and since 2006 he has worked remotely, mostly for
  companies based in the United States." → "His career runs from his first job, in 2002, to his latest contract,
  which ended in November 2026, and since 2006 he has worked remotely, mostly for companies based in the United
  States."
- PT: "A carreira vai do primeiro emprego, em 2002, até hoje, e desde 2006 ele trabalha remotamente, a maior parte
  para empresas dos Estados Unidos." → "A carreira vai do primeiro emprego, em 2002, ao contrato mais recente, que
  terminou em novembro de 2026, e desde 2006 ele trabalha remotamente, a maior parte para empresas dos Estados
  Unidos."

N2, "Zero-knowledge tooling at Aleo", a sentence added at the end:
- EN: (none) → "Alongside it he kept a part-time contract with Titan Shark Technology Group."
- PT: (none) → "Em paralelo, manteve um contrato de meio período com a Titan Shark Technology Group."

N3, "A SaaS backend at Titan Shark (2024 to 2026)":
- EN, first sentence: "From March 2024 to November 2026 he was a senior software engineer at Titan Shark
  Technology Group, on a remote contract: a few hours a week until March 2025, then full-time from April 2025." →
  "From March 2024 to November 2026 he was a senior software engineer at Titan Shark Technology Group, on a remote
  contract. It began after Alert Logic as a part-time contract of 20 to 30 hours a month, which he kept through his
  Aleo contract, and he went full-time in April 2025, when the Aleo contract ended."
- EN, a last sentence added: "The contract ended on November 30, 2026, and he is available for a new one."
- PT, first sentence: "De março de 2024 a novembro de 2026 foi Senior Software Engineer na Titan Shark Technology
  Group, num contrato remoto: algumas horas por semana até março de 2025 e tempo integral a partir de abril de
  2025." → "De março de 2024 a novembro de 2026 foi Senior Software Engineer na Titan Shark Technology Group, num
  contrato remoto. Começou depois da Alert Logic como um contrato de meio período, de 20 a 30 horas por mês, que ele
  manteve durante o contrato com a Aleo, e passou a tempo integral em abril de 2025, quando o contrato da Aleo
  terminou."
- PT, a last sentence added: "O contrato terminou em 30 de novembro de 2026, e ele está disponível para um novo."

N4, "Why AI, and what he studies" (heading and both paragraphs):
- EN, old heading and text: "## Why AI, and what he studies" / "His interest in AI began years ago, when he
  studied the basics of neural networks. He sees companies adopting AI in their systems and automating tasks with
  it, and his goal is to become an AI architect, which is why he is pursuing two degrees. His site presents him as
  a senior backend engineer working on applied AI: connecting AI agents to real backends, as with the MCP server
  at Titan Shark." / "He is studying for a Technologist Degree in Artificial Intelligence and Machine Learning at
  UNIASSELVI (May 2026 to late 2028) and a Postgraduate Specialization in Software Engineering with AI at Full
  Cycle Tech (August 2026 to August 2027); both are in progress."
- EN, new: "## AI in production, and what he studies" / "His AI work runs in production. At Titan Shark he built
  on his own, and shipped to production, an MCP server that lets AI agents edit and publish customer sites. This
  site is another example: an AI agent he built that answers questions about his work from documents he reviewed,
  citing a source for every claim, with an eval set that every new corpus version must pass before it goes live,
  and public dashboards for its traces, evals and costs. He builds it with AI coding agents (Claude Code) in a
  fixed workflow that keeps him in control: design documents first, a plan per task that he approves, tests
  first, and a review loop before each merge." / "He keeps studying the field: a Technologist Degree in Artificial
  Intelligence and Machine Learning at UNIASSELVI (May 2026 to late 2028) and a Postgraduate Specialization in
  Software Engineering with AI at Full Cycle Tech (August 2026 to August 2027), both in progress. His interest in
  AI began years ago, with the basics of neural networks, and his goal is to become an AI architect."
- PT, old heading and text: "## Por que IA, e o que ele estuda" / "O interesse dele por IA começou anos atrás,
  quando estudou o básico de redes neurais. Ele vê as empresas adotando IA nos seus sistemas e automatizando
  tarefas com ela, e o objetivo dele é se tornar um arquiteto de IA, e por isso cursa duas graduações. O site o
  apresenta como engenheiro backend sênior em IA aplicada: ligar agentes de IA a backends reais, como no servidor
  MCP da Titan Shark." / "Ele cursa Tecnólogo em Inteligência Artificial e Machine Learning na UNIASSELVI (de maio
  de 2026 ao fim de 2028) e uma pós-graduação (especialização) em Engenharia de Software com IA na Full Cycle Tech
  (de agosto de 2026 a agosto de 2027); os dois cursos estão em andamento."
- PT, new: "## IA em produção, e o que ele estuda" / "O trabalho dele com IA roda em produção. Na Titan Shark
  construiu sozinho, e colocou em produção, um servidor MCP que permite a agentes de IA editar e publicar os sites
  dos clientes. Este site é outro exemplo: um agente de IA construído por ele que responde perguntas sobre o
  trabalho dele a partir de documentos que ele revisou, citando uma fonte para cada afirmação, com um eval set que
  toda nova versão do corpus precisa passar antes de ir ao ar e painéis públicos com os traces, as evals e os
  custos. Ele o constrói com agentes de IA de código (Claude Code), num fluxo fixo que o mantém no controle:
  documentos de projeto primeiro, um plano por tarefa que ele aprova, testes primeiro e um ciclo de revisão antes
  de cada merge." / "Ele segue estudando a área: Tecnólogo em Inteligência Artificial e Machine Learning na
  UNIASSELVI (de maio de 2026 ao fim de 2028) e uma pós-graduação (especialização) em Engenharia de Software com IA
  na Full Cycle Tech (de agosto de 2026 a agosto de 2027), os dois em andamento. O interesse dele por IA começou
  anos atrás, com o básico de redes neurais, e o objetivo dele é se tornar um arquiteto de IA."

**Corpus, `resume-en.md` and `resume-pt.md`**

R1, "Skills", spoken languages:
- EN: "Portuguese (native), English (C1)." → "Portuguese (native), English (fluent, C1)."
- PT: "português (nativo), inglês (C1)." → "português (nativo), inglês (fluente, C1)."

R2, "Experience: Titan Shark Technology Group Inc", the period line:
- EN: "Senior Software Engineer, remote contract, March 2024 to November 2026 (a few hours a week until March 2025,
  full-time from April 2025)." → "Senior Software Engineer, remote contract, March 2024 to November 2026
  (part-time, 20 to 30 hours a month, until March 2025; full-time from April 2025)."
- PT: "Senior Software Engineer, contrato remoto, de março de 2024 a novembro de 2026 (algumas horas por semana até
  março de 2025, em tempo integral a partir de abril de 2025)." → "Senior Software Engineer, contrato remoto, de
  março de 2024 a novembro de 2026 (meio período, de 20 a 30 horas por mês, até março de 2025; tempo integral a
  partir de abril de 2025)."

**Eval set, `facts.yaml` (expected answers) and `unanswerable.yaml`**

E1, `en-location-timezone`: "In Passo Fundo, Rio Grande do Sul, Brazil, in GMT-3, which overlaps well with US and
European business hours." → "In Passo Fundo, Rio Grande do Sul, Brazil, in GMT-3, which overlaps with US Eastern
and Central business hours and with part of the European working day."

E2, `pt-location-timezone`: "Em Passo Fundo, no Rio Grande do Sul, no fuso GMT-3, que tem boa sobreposição com o
horário comercial dos Estados Unidos e da Europa." → "Em Passo Fundo, no Rio Grande do Sul, no fuso GMT-3, que tem
horário comercial em comum com o leste e o centro dos Estados Unidos e com parte do dia de trabalho europeu."

E3, `en-contract-type`: "As a contractor (PJ, a Brazilian legal entity) based in Brazil." → "As a contractor, not
as an employee: B2B contracts as a PJ (a Brazilian legal entity), in USD or EUR, working remotely from Brazil."

E4, `pt-contract-type`: "Como prestador de serviços (PJ), a partir do Brasil." → "Como prestador de serviços (PJ),
não como CLT: contratos B2B, em dólar ou euro, trabalhando remotamente a partir do Brasil."

E5, `en-looking-for`: "Long-term contracts with companies abroad, and also smaller freelance projects: Python
backends, APIs and LLM integrations." → "Remote contracts, not employment: long-term contracts (senior Python and
AWS backend, AI infrastructure, MCP and agent backends) and short projects or freelance work (architecture reviews,
legacy-to-cloud migrations, production RAG or agent pipelines); he is available now for a new contract."

E6, `pt-looking-for`: "Contratos de longo prazo com empresas do exterior, e também projetos menores como
freelancer: backends em Python, APIs e integrações com LLM." → "Contratos remotos, não emprego: contratos de longo
prazo (backend sênior em Python e AWS, infraestrutura de IA, backends de MCP e de agentes) e projetos curtos ou
freelance (revisão de arquitetura, migração de sistemas legados para a nuvem, pipelines de RAG ou de agentes em
produção); ele está disponível agora para um novo contrato."

E7, `en-titan-dates`: "Full-time from April 2025 (a few hours a week before that); the contract ran until November
2026." → "Full-time from April 2025, when his Aleo contract ended (before that, a part-time contract of 20 to 30
hours a month, from March 2024); the contract ended on November 30, 2026."

E8, `unanswerable.yaml`, in place of `en-start-date`: `id: en-azure`, `question: Has André worked with Microsoft
Azure?`, `expect: {outcomes: [abstained]}`.

E9, `unanswerable.yaml`, in place of `pt-start-date`: `id: pt-kubernetes`, `question: O André já rodou cargas de
trabalho em Kubernetes?`, `expect: {outcomes: [abstained]}`.

## Files and interfaces

zorzo-site:

- `src/components/HomePage.astro`: `p.hire` after `p.lede-sub`; the Titan Shark stretch without `now`; the
  `.seg-part` lead-in in `.strip`; the end label "2026"; the Titan Shark `li` without `current`, its period
  `2024 – 2026`; `ul.offers` after the contact paragraph.
- `src/i18n/en.json`, `src/i18n/pt.json`: `career.available`, `career.hire`, `contact.offers.{long,short}.{title,
  text}` (new); `career.roles.titan`, `contact.body` (changed); `career.now`, `career.present` (removed).
- `src/styles/styles.css`: `.hire`, `.hire b`, `.seg-part`, `.seg-part.is-lit`, `.offers` (new); `.seg.now`,
  `.seg.now::after`, `@keyframes now-pulse`, its reduced-motion rule, `.roles li.current` (removed); the
  reduced-motion transition rule gains `.seg-part`.
- `src/scripts/ui/career.js`: `initCareer(root)` lights `.seg-part[data-role]` with its role (the `lightable`
  list); the pick is unchanged. Its header comment names the lead-in.
- `tests/build/site.test.mjs`: `ownText("/")` and two new cases (AC1, AC4).
- `tests/e2e/career.spec.ts`: the `titan` tips, `openStrip`'s `settled` without the `.seg.now` exception and its
  comment, one new case (AC4).
- `docs/lld.md`: section 2, already updated in this plan's branch (below).

zorzo-api:

- `domains/zorzo/src/domain_zorzo/corpus/faq-en.md`, `faq-pt.md` (F1 to F8), `narrative-en.md`, `narrative-pt.md`
  (N1 to N4), `resume-en.md`, `resume-pt.md` (R1, R2): text and `updated`.
- `domains/zorzo/src/domain_zorzo/evals/facts.yaml` (E1 to E7), `unanswerable.yaml` (E8, E9).
- `tests/ingest/test_career_facts.py` (new): `FACTS` (fact → language → list of `(doc_key, phrase)`, from the table
  "Which documents carry each fact" and the approved texts), `REPLACED` (language → phrases no career document may
  hold), two tests (AC3).
- Task folder: `eval-run.md`, `text-check.md`, `manual-check.md` and its screenshots, `review-nits.md` if any.

## Existing tests that change

- `tests/e2e/career.spec.ts` (zorzo-site): the `titan` pop-up text, "2025 – present" / "2025 – atual" → "2024 –
  2026", because the role ended; `openStrip` no longer excepts the `.seg.now` pulse from `settled`, because the
  pulse is gone.
- `tests/build/site.test.mjs` (zorzo-site): `ownText("/")` gains the hiring line's two strings.
- No zorzo-api test changes: `test_zorzo_eval_set.py`'s sizes (8 `facts`, 10 abstentions a language) and
  nightly subset hold, and `test_corpus_posts.py`'s references don't point into the changed files.

## Data change

A new corpus version: locally, the two retrieval candidates (never activated); in production, the corpus job or
the first production ingest after merge, activated only when its pre-release run passes. The eval set changes
with it (E1 to E9); no models config, schema or published-data format change. The answer cache starts empty for
the new version, as for any corpus version.

## Documents updated

- zorzo-site `docs/lld.md`, section 2 "Modules", "Below the hero": the career section's hiring line (`p.hire`, from
  `career.available` and `career.hire`) and the contact section's paragraph, offers list (`ul.offers`) and links.
- zorzo-site `docs/lld.md`, section 2 "Modules", "Career strip": no stretch or card marked current, the end label a
  year; a part-time phase overlapping another stretch drawn as a lead-in (`.seg-part`), never picked by the
  pointer and lit with its role.
- zorzo-api `docs/features/05-site-in-production/tasks/21-positioning-for-international-hiring/task.md`: Status
  "in progress".
