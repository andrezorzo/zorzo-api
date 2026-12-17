# Keyword research for F05-T16

The research behind every page's primary term, title and description (plan, decision "Keyword research"). Read on
2026-12-16. The texts written from it are in `text-check.md`; the owner's verdict on each page is recorded there.

## Sources, and what each one gave

| Code | Source | How it was read | Result |
| --- | --- | --- | --- |
| G-US | Google autocomplete, English, US | `suggestqueries.google.com/complete/search?client=firefox&hl=en&gl=us` | read |
| G-BR | Google autocomplete, Portuguese, Brazil | the same, `hl=pt-BR&gl=br` | read |
| B-US | Bing suggestions, English, US | `api.bing.com/osjson.aspx?market=en-US` | read |
| B-BR | Bing suggestions, Portuguese, Brazil | the same, `market=pt-BR` | read |
| WS | First results page, English, US | the implementing agent's web search tool (US results only) | read, for the long-tail check |
| — | Google Trends (Explore, related queries) | `trends.google.com/trends/api/explore` | **refused**: HTTP 429 to an automated read |
| — | Google results page ("People also ask", "Related searches") | `google.com/search` | **refused**: the page asks for JavaScript |
| — | Bing results page (related searches, "People also ask") | `bing.com/search` | **refused**: it answered an automated read with unrelated results (a query on RAG evaluation came back with baseball pages), so nothing from it is used |
| — | Google Keyword Planner | owner step | **declined**: on 2026-12-16 the owner chose not to set up the Google Ads account it needs, so there are no exports |

How it was read: 250 seed terms (122 English, 128 Portuguese; each subject lists the main ones below), each sent once
to Google and once to Bing in its language, with a pause between requests and a generic browser client name. No
personal data went into a query. The owner's name was searched as the home page's subject. Each search returns up to
10 Google and 24 Bing suggestions.
For each subject, the lists below keep only the relevant ones.
English "worldwide" has no separate autocomplete reading. Autocomplete is read for the US, and the worldwide view
is in the Trends links below.

The Playwright fallback of the `browse` skill (the gstack daemon) failed to start on this machine (missing package
`diff`), so no browser read was made. One retry of Trends with a session cookie was blocked by this session's
permission check, so Trends is left to the owner.

### Volumes: missing

No source gives volumes: the owner declined the Keyword Planner (2026-12-16) and Trends refused the automated read.
Two signals stand in for volume:

- **Presence and depth.** A term counts when it shows up in autocomplete, in both engines when it does. A term
  whose suggestions run deep (10 completions, as "rag evaluation" has) is searched more than one with a single
  completion ("rag com citações abnt").
- **Trends' relative interest**, still to read: the links below compare each page's chosen term with its rivals over
  12 months, per country. The owner opens each one and notes the order of the lines. A term at 0 next to its rivals
  is the signal to rethink it in the text check. Each subject's "Volume" line says which link covers it.

Trends links (12 months; at most 5 terms each). "US" and "worldwide" are for English, "BR" for Portuguese:

- T1, home, US: <https://trends.google.com/trends/explore?date=today%2012-m&geo=US&q=senior%20backend%20engineer,python%20backend%20engineer,backend%20developer%20portfolio,mcp%20server%20engineer&hl=en-US>
  (worldwide: <https://trends.google.com/trends/explore?date=today%2012-m&q=senior%20backend%20engineer,python%20backend%20engineer,backend%20developer%20portfolio,mcp%20server%20engineer&hl=en-US>)
- T2, home, BR: <https://trends.google.com/trends/explore?date=today%2012-m&geo=BR&q=desenvolvedor%20backend%20s%C3%AAnior,desenvolvedor%20python%20s%C3%AAnior,engenheiro%20de%20ia,desenvolvedor%20backend&hl=pt-BR>
- T3, blog index, US: <https://trends.google.com/trends/explore?date=today%2012-m&geo=US&q=rag%20in%20production,building%20an%20ai%20agent,llm%20engineering%20blog,ai%20agent%20blog&hl=en-US>
  (worldwide: <https://trends.google.com/trends/explore?date=today%2012-m&q=rag%20in%20production,building%20an%20ai%20agent,llm%20engineering%20blog,ai%20agent%20blog&hl=en-US>)
- T4, blog index, BR: <https://trends.google.com/trends/explore?date=today%2012-m&geo=BR&q=rag%20na%20pr%C3%A1tica,blog%20sobre%20ia,como%20criar%20um%20agente%20de%20ia,rag%20em%20produ%C3%A7%C3%A3o&hl=pt-BR>
- T5, How this was built, US: <https://trends.google.com/trends/explore?date=today%2012-m&geo=US&q=spec%20driven%20development,claude%20code%20prd,claude%20code%20planning,claude%20code%20tdd,claude%20code%20workflow&hl=en-US>
  (worldwide: <https://trends.google.com/trends/explore?date=today%2012-m&q=spec%20driven%20development,claude%20code%20prd,claude%20code%20planning,claude%20code%20tdd,claude%20code%20workflow&hl=en-US>)
- T6, How this was built, BR: <https://trends.google.com/trends/explore?date=today%2012-m&geo=BR&q=spec%20driven%20development,hld%20e%20lld,programa%C3%A7%C3%A3o%20com%20agentes%20de%20ia,code%20review%20com%20ia,claude%20code%20skills&hl=pt-BR>
- T7, How the site is evaluated (parts 1–5), US: <https://trends.google.com/trends/explore?date=today%2012-m&geo=US&q=rag%20evaluation,rag%20evaluation%20metrics,rag%20evaluation%20dataset,llm%20judge%20calibration,llm%20regression%20testing&hl=en-US>
  (worldwide: <https://trends.google.com/trends/explore?date=today%2012-m&q=rag%20evaluation,rag%20evaluation%20metrics,rag%20evaluation%20dataset,llm%20judge%20calibration,llm%20regression%20testing&hl=en-US>)
- T8, How the site is evaluated (the rest) and the round, US: <https://trends.google.com/trends/explore?date=today%2012-m&geo=US&q=rag%20evaluation,eval%20gate,llm%20evals%20dashboard,llm%20fallback%20chain,free%20llm%20api%20comparison&hl=en-US>
  (worldwide: <https://trends.google.com/trends/explore?date=today%2012-m&q=rag%20evaluation,eval%20gate,llm%20evals%20dashboard,llm%20fallback%20chain,free%20llm%20api%20comparison&hl=en-US>)
- T9, How the site is evaluated (parts 1–4), BR: <https://trends.google.com/trends/explore?date=today%2012-m&geo=BR&q=avalia%C3%A7%C3%A3o%20de%20llm,golden%20dataset,m%C3%A9tricas%20de%20avalia%C3%A7%C3%A3o,llm%20as%20a%20judge,evals%20de%20ia&hl=pt-BR>
- T10, How the site is evaluated (the rest) and the round, BR: <https://trends.google.com/trends/explore?date=today%2012-m&geo=BR&q=avalia%C3%A7%C3%A3o%20de%20llm,teste%20de%20regress%C3%A3o,testes%20de%20llm,fallback%20llm,api%20de%20ia%20gratuita&hl=pt-BR>
- T11, Reading the dashboard, US: <https://trends.google.com/trends/explore?date=today%2012-m&geo=US&q=llm%20observability%20dashboard,ai%20agent%20monitoring%20dashboard,ai%20agent%20performance%20metrics,llm%20cost%20tracking,prompt%20injection%20defense&hl=en-US>
  (worldwide: <https://trends.google.com/trends/explore?date=today%2012-m&q=llm%20observability%20dashboard,ai%20agent%20monitoring%20dashboard,ai%20agent%20performance%20metrics,llm%20cost%20tracking,prompt%20injection%20defense&hl=en-US>)
- T12, Reading the dashboard, BR: <https://trends.google.com/trends/explore?date=today%2012-m&geo=BR&q=observabilidade%20de%20agentes%20de%20ia,monitoramento%20de%20agentes%20de%20ia,dashboard%20de%20ia,custo%20de%20llm,prompt%20injection&hl=pt-BR>
- T13, Understanding the code, US: <https://trends.google.com/trends/explore?date=today%2012-m&geo=US&q=langgraph%20rag,langgraph%20fastapi,rag%20ingestion%20pipeline,astro%20three.js,rag%20architecture&hl=en-US>
  (worldwide: <https://trends.google.com/trends/explore?date=today%2012-m&q=langgraph%20rag,langgraph%20fastapi,rag%20ingestion%20pipeline,astro%20three.js,rag%20architecture&hl=en-US>)
- T14, Understanding the code, BR: <https://trends.google.com/trends/explore?date=today%2012-m&geo=BR&q=rag%20com%20langgraph,langgraph%20rag,rag%20com%20pgvector,ingest%C3%A3o%20de%20documentos,rag%20python&hl=pt-BR>
- T15, the lone posts, US: <https://trends.google.com/trends/explore?date=today%2012-m&geo=US&q=ai%20portfolio%20chatbot,rag%20chatbot,portfolio%20chatbot,free%20llm%20api,best%20free%20llm%20api&hl=en-US>
  (worldwide: <https://trends.google.com/trends/explore?date=today%2012-m&q=ai%20portfolio%20chatbot,rag%20chatbot,portfolio%20chatbot,free%20llm%20api,best%20free%20llm%20api&hl=en-US>)
- T16, the lone posts, BR: <https://trends.google.com/trends/explore?date=today%2012-m&geo=BR&q=chatbot%20com%20rag,chatbot%20portfolio,api%20de%20ia%20gratuita,llm%20gratuito,modelos%20gratuitos%20openrouter&hl=pt-BR>

Long-tail terms like "llm judge calibration" often sit at 0 in Trends, even next to each other. A 0 there means
"too small to chart", not "never searched", since autocomplete already showed the term. Search Console's first
reading after launch (decision "The live site") is the real check.

## How a term was chosen

Per page and language, one primary term (plan, "Choosing"), on four checks:

1. **Searched:** it shows up in at least one source above, named next to it.
2. **True to the post:** what the post really covers, read in the corpus file (or the round's `post-*.md`), not
   in the title alone.
3. **Winnable by a personal site:** long tail over head terms. The first results page (WS, English) was read for
   the head terms. "rag evaluation metrics" is held by vendor docs (NVIDIA, IBM, Microsoft, Elastic), yet personal
   blogs (github.io pages, Medium, dev.to) also make that page, so a specific post can get in. "llm as a judge" is
   all arXiv and vendor docs, so a long-tail form was taken. "spec driven development with claude code", "ai resume
   chatbot", "free llm api comparison" and "langgraph rag agent … fastapi" are held mostly by dev.to posts and
   personal pages: winnable.
4. **Unique in its language.** It also has to fit, word for word, in a title of at most 60 characters and a
   description of at most 160 (the check compares lowercase text, accents as written). So a term is a phrase that
   reads naturally inside a sentence.

Portuguese terms come from Brazilian searches, not from translating the English terms. Brazilians search much of this
subject in English ("llm as a judge o que é", "spec driven development claude code", "langgraph rag"), and
some Portuguese seeds return nothing or another subject ("avaliação de rag" and "como avaliar rag" complete to
*Ragnarok*; "rag em produção" completes to "produção textual"). So a Portuguese term can be English words
that Brazilians type.

**Finding that applies to every post:** no post in the corpus says "RAG" or "chatbot" (they say "AI agent",
"passages", "retrieval"), yet both words lead the searches in both languages. The search titles and descriptions
(zorzo-site, not corpus text) may use "RAG" because it is true: the agent retrieves passages and answers from
them. The corpus proposals below add the word where a post explains the architecture.

## Chosen primary terms, at a glance

| Page | English | Portuguese |
| --- | --- | --- |
| Home | andré de castro zorzo | andré de castro zorzo |
| Blog index | rag in production | rag na prática |
| Series: How this was built | spec driven development with claude code | spec driven development |
| · idea-to-spec | claude code prd | hld e lld |
| · tasks-and-plans | claude code planning | programação com agentes de ia |
| · code-to-merge | claude code tdd | code review com ia |
| Series: How the site is evaluated | how to evaluate a rag chatbot | avaliação de llm |
| · eval-set (1) | rag evaluation dataset | golden dataset |
| · layers-and-metrics (2) | rag evaluation metrics | métricas de avaliação |
| · eval-judge (3) | llm judge calibration | llm as a judge |
| · activation-gate (4) | eval gate | evals de ia |
| · pre-release-and-nightly-runs (5) | llm regression testing | teste de regressão |
| · reading-the-evals-page (6) | llm evals dashboard | testes de llm |
| · model-rounds (7) | llm fallback chain | fallback llm |
| Series: Reading the dashboard | llm observability dashboard example | observabilidade de agentes de ia |
| · reading-the-dashboard (1) | ai agent monitoring dashboard | monitoramento de agentes de ia |
| · overview-activity (2) | ai agent performance metrics | dashboard de ia |
| · overview-status (3) | llm cost tracking | custo de llm |
| · trace-and-sources (4) | llm trace viewer | tracing llm |
| · defenses (5) | prompt injection defense layers | como evitar prompt injection |
| Series: Understanding the code | langgraph rag agent example | rag com langgraph |
| · request (1) | langgraph fastapi streaming | rag com pgvector |
| · backend (2) | rag ingestion pipeline | ingestão de documentos |
| · site (3) | astro three.js | astro three.js |
| Lone: how-the-site-works | ai portfolio chatbot | chatbot com rag |
| Lone: round 1 (free models) | free llm api comparison | api de ia gratuita |

Within each language, all 26 terms are different. "andré de castro zorzo" and "astro three.js" are the same in
both languages, which the rule allows: it only bars a repeat within one language.

Confidence is marked per choice: **high** (both engines, deep suggestions, true to the post), **medium** (one engine
or a shallow suggestion), **low** (weak signal or a near miss in meaning; to be weighed in the text check).

---

## Home page (the person)

What the page is: André de Castro Zorzo, senior backend engineer (Python, AWS, distributed systems, LLM
integrations and MCP), remote for US teams since 2006, based in Brazil (résumé in the corpus, `resume-en.md`).

### English

- **Seeds:** andre zorzo; andré de castro zorzo; senior backend engineer python; python backend engineer remote;
  remote backend engineer brazil; backend engineer llm; mcp server engineer; python aws backend engineer; hire
  senior python developer; backend developer portfolio; senior backend engineer portfolio.
- **Found (2026-12-16):**
  - "andre zorzo" (G-US: it completes to itself), so Google already knows the name as a query. "andré de
    castro zorzo" completes to nothing of his (G-US, B-US).
  - WS for "André de Castro Zorzo": no page about him, only other André Castros (footballers, a journalist). The
    name is free to win.
  - "senior backend engineer python", "senior backend developer python", "senior software engineer python remote"
    (G-US). "senior python developer jobs" (B-US).
  - "python backend engineer remote", "python backend developer remote jobs worldwide", "remote backend engineer
    jobs" (G-US, B-US).
  - "remote backend engineer brazil", "… brazil usa", "… brazil salary" (G-US).
  - "hire senior python developer in brazil", "hire senior python developer remote" (G-US).
  - "mcp server engineer", "… job description" (G-US). "llm backend engineer", "software engineer llm
    applications and ai agents" (G-US).
  - "backend developer portfolio", "… website", "… examples" (G-US, B-US).
- **Volume:** missing. Relative interest is in T1.
- **Chosen: `andré de castro zorzo`** (high). A page about one person ranks first for that person's name. That is
  the query a recruiter types after seeing his LinkedIn or résumé, and no one else competes for it (WS). The
  role terms are head terms held by job boards and can't be won by a personal page. They still go into the
  title and description, so the page matches them and they show when the name is searched:
  "senior backend engineer", "Python", "AWS", "remote", "LLM", "MCP". Suggested form: title "André de Castro
  Zorzo · Senior Backend Engineer (Python, AWS, AI)". The description names Python, AWS, distributed systems, LLM
  integrations, MCP, remote for US teams, Brazil.
- **Secondary (in the description, not primary):** senior backend engineer python; remote backend engineer
  brazil; hire senior python developer in brazil.
- **GEO questions** (what an assistant gets asked): "who is André de Castro Zorzo" (no source has it yet; it is
  the question a recruiter puts to an assistant); "hire senior python developer in brazil" (G-US); "remote backend
  engineer brazil usa" (G-US). The `Person` JSON-LD (`jobTitle`, `knowsAbout`, `sameAs`) is what answers these.

### Portuguese

- **Seeds:** andré zorzo; engenheiro backend sênior; engenheiro backend python; desenvolvedor backend python
  remoto; desenvolvedor python sênior; trabalhar remoto para empresa americana; desenvolvedor backend aws;
  engenheiro de ia; engenheiro backend remoto; desenvolvedor backend sênior; vagas backend python remoto;
  portfólio desenvolvedor backend.
- **Found (2026-12-16):**
  - "andre zorzo" (G-BR).
  - "desenvolvedor backend sênior" (G-BR, B-BR) and "desenvolvedor python sênior" (G-BR).
  - "engenheiro backend sênior o que é" (G-BR only). "engenheiro backend python" returns nothing in either
    engine. In Brazil the job is searched as *desenvolvedor*, not *engenheiro*.
  - "engenheiro de ia", "… vagas", "… o que faz" (G-BR, B-BR: deep).
  - "trabalhar remoto para empresa americana" (G-BR), "trabalho remoto eua para brasileiros" (B-BR).
  - "vagas backend python remoto brasil" (G-BR) and "portfolio desenvolvedor backend" (G-BR).
- **Volume:** missing. Relative interest is in T2.
- **Chosen: `andré de castro zorzo`** (high), for the same reason as in English. **Secondary for the description:**
  "desenvolvedor backend sênior" (both engines). In Brazil the role is searched as *desenvolvedor*, not the
  site's current *engenheiro*, so the description should carry both words, for example "Engenheiro (desenvolvedor)
  backend sênior" or "desenvolvedor backend sênior" in the sentence. Also "Python", "AWS", "IA", "remoto para
  empresas dos EUA".
- **GEO questions:** "quem é André de Castro Zorzo" (no source); "trabalho remoto eua para brasileiros" (B-BR).

### Corpus proposals (home)

None. The home page's texts live in zorzo-site, and the résumé's wording ("Senior Backend Engineer | Python, AWS &
AI Integration") already matches the English terms.

---

## Blog index

What the page is: the list of every post. Build notes of a working AI agent (RAG) that answers questions about
André: how it was built, evaluated and watched, with its code explained.

### English

- **Seeds:** building an ai agent; ai agent blog; rag in production; llm engineering blog.
- **Found (2026-12-16):**
  - "rag in production" (G-US, B-US). Its suggestions go deep: "… book", "… github", "… medium", "… reddit",
    "agentic rag in production". B-US adds "production rag system" and "production grade rag".
  - "building an ai agent", "… from scratch", "… in python", "… with claude" (G-US, B-US: a head term).
  - "ai agent blog", "ai agent development blog" (G-US).
  - "llm engineering blog" (G-US, shallow).
- **Volume:** missing. Relative interest is in T3.
- **Chosen: `rag in production`** (medium-high). It names what the blog is about, a RAG agent live in production
  with its evals, dashboard and cost, and searchers look for real write-ups like this one. "building an ai agent"
  is a head term held by vendor tutorials (Copilot, Gemini, Azure in the suggestions themselves). Suggested title:
  "Blog · RAG in production, built and measured · André de Castro Zorzo" (trim to 60).
- **GEO questions:** "how does rag work in production" (from "how does rag work" G-US/B-US plus "rag in
  production"); "how to build an ai agent that answers questions on a website" (G-US).

### Portuguese

- **Seeds:** como criar um agente de ia; agente de ia; rag na prática; blog de ia; blog sobre ia; rag em produção;
  agente de ia em produção; llm em produção.
- **Found (2026-12-16):**
  - "rag na prática" (G-BR, B-BR) and "sistemas rag na prática" (G-BR).
  - "como criar um agente de ia" with deep suggestions, mostly no-code ("no chatgpt", "para whatsapp")
    (G-BR, B-BR).
  - "blog sobre ia" and "blog sobre inteligencia artificial" (G-BR, B-BR), both head terms.
  - "rag em produção" leads to "rag em produção textual" (G-BR), another meaning (school writing). "agente de ia em
    produção" and "llm em produção" return nothing.
- **Volume:** missing. Relative interest is in T4.
- **Chosen: `rag na prática`** (medium). It shows in both engines, it is what the blog is (RAG in practice, measured),
  and it has none of the ambiguity of "rag em produção". "como criar um agente de ia" is searched more, but for
  no-code tools, and big sites hold it.
- **GEO questions:** "o que é rag em ia" (G-BR, B-BR); "o que é um agente de ia" (G-BR, B-BR).

### Corpus proposals (blog index)

None (no corpus text).

---

## Series: How this was built (Como este site foi feito)

What it covers: the workflow with AI coding agents (Claude Code), from product brief to merged code. Part 1: product
brief, HLD/LLD/ADRs, PRD, grilling and domain-modeling, the spec. Part 2: tasks as tracer bullets, waves in
parallel, the plan-task skill, the plan commit, the task folder. Part 3: the implement skill, TDD, the review loop,
findings, the pull request, merge by risk tier, secrets and costs.

### English

- **Seeds:** claude code workflow; spec driven development; ai coding agent workflow; claude code skills; product
  brief; prd vs spec; tracer bullet development; claude code plan; ai code review; tdd with ai; claude code tdd;
  claude code pull request; claude code prd; hld vs lld; claude code spec; claude code planning; claude code
  parallel agents; claude code worktrees; claude code review loop; ai code review loop; how to use claude code; what
  is spec driven development.
- **Found (2026-12-16):**
  - "spec driven development" (G-US, B-US: deep). Its completions include "… with claude code", "… claude code",
    "… ai", "… vs test driven development", "… vs vibe coding", "… example". "claude code spec driven development",
    "claude code spec workflow" (G-US, B-US). "what is spec driven development with ai" (G-US, B-US).
  - "claude code workflow(s)", "… example", "… tips" (G-US, B-US).
  - "claude code skills", "… examples", "… best practices" (G-US, B-US: deep).
  - "claude code prd", "… skill", "… template", "… example" (G-US, B-US). "prd vs spec", "prd vs spec driven
    development" (G-US, B-US). "hld vs lld", "… system design" (G-US, B-US: a system-design interview term).
    "product brief vs prd" (G-US).
  - "claude code planning", "… skill", "… with files" (G-US, B-US). "claude code plan mode" (G-US, B-US: a
    feature these posts don't use). "claude code parallel agents worktree" and "claude code worktrees workflow"
    (G-US). "tracer bullet software development" (G-US, B-US).
  - "claude code tdd", "… workflow", "… skill" (G-US, B-US). "tdd with ai agents" (G-US). "claude code pull request
    review" (G-US, B-US). "ai code review" (head; tool vendors). "claude code review loop" (G-US, shallow).
  - WS for "spec driven development with claude code": DataCamp, Analytics Vidhya, Augment, Tessl and many dev.to
    posts. Winnable with a real worked example.
- **Volume:** missing. Relative interest is in T5.
- **Chosen:**
  - **Series: `spec driven development with claude code`** (high). It is exactly what the series shows end to end, a
    real project's documents and skills, and the results are tutorials and dev.to posts.
  - **idea-to-spec: `claude code prd`** (medium). The post's core is the document path before code, with the
    `prd` skill in it (G-US, B-US list "claude code prd skill" and "… template"). "hld vs lld" is more searched,
    but as a system-design interview topic, and the post doesn't compare the two. Suggested title: "From idea to
    spec: the brief, a Claude Code PRD and the spec".
  - **tasks-and-plans: `claude code planning`** (medium-high). The post is a planning workflow (tasks, waves, a plan
    approved before code), and "claude code planning skill" (G-US, B-US) matches its `plan-task` skill. The
    description should say it is not plan mode, so a searcher for plan mode isn't misled.
  - **code-to-merge: `claude code tdd`** (high). Both engines; "claude code tdd workflow" (G-US) is the post's
    opening (`implement` calls `tdd`). Its review loop and merge by risk go into the description.
- **GEO questions:** "what is spec driven development with ai" (G-US, B-US); "how to use claude code effectively"
  (B-US); "spec driven development vs test driven development" (G-US); "prd vs spec" (G-US, B-US).

### Portuguese

- **Seeds:** claude code; spec driven development; desenvolvimento orientado a especificação; como usar claude code;
  programar com ia; agentes de código; tdd com ia; code review com ia; prd produto; o que é tracer bullet; claude
  code skills; claude code fluxo; desenvolvimento com ia; programação com agentes de ia; tdd claude code; revisão
  de código com ia; prd o que é; hld e lld; documento de requisitos; plano de implementação; como usar o claude
  code; o que é spec driven development.
- **Found (2026-12-16):**
  - "spec driven development" (B-BR). Its completions: "… o que é", "… claude code", "… em portugues", "… curso"
    (G-BR). "o que é spec driven development", "o que é sdd spec driven development" (G-BR, B-BR).
  - "desenvolvimento orientado a especificação" (G-BR, alone) and "sdd desenvolvimento orientado a especificação"
    (B-BR): the Portuguese name exists but is barely searched.
  - "hld e lld", "documentação hld e lld", "hld lld adr" (G-BR). "projeto hld e lld" (B-BR).
  - "prd o que é", "o que é um prd", "prd o que é software" (G-BR, B-BR). "documento de requisitos do produto"
    (G-BR).
  - "programação com agentes de ia", "… no brasil" (G-BR). "melhor agente de ia para programação" (B-BR). "programar
    com ia" (G-BR, B-BR; general).
  - "claude code skills" (G-BR, B-BR: deep). "como usar o claude code", "… da melhor forma" (G-BR, B-BR).
  - "code review com ia", "como fazer code review com ia" (G-BR). "ia para code review" (B-BR). "tdd claude
    code", "tdd workflow claude code" (G-BR, B-BR). "tdd com ia" (G-BR, alone).
  - "tracer bullet" means nothing in Portuguese (only games). "plano de implementação" is public-policy
    documents.
- **Volume:** missing. Relative interest is in T6.
- **Chosen:**
  - **Series: `spec driven development`** (high). Brazilians search the English name ("o que é", "em portugues",
    "curso"), and the series shows it. The Portuguese name is too rarely searched.
  - **idea-to-spec: `hld e lld`** (medium). "documentação hld e lld" and "hld lld adr" (G-BR) are exactly the
    post's architecture documents (HLD, LLD and ADRs), in a Portuguese phrase. Suggested title: "Da ideia à spec:
    brief, PRD, HLD e LLD".
  - **tasks-and-plans: `programação com agentes de ia`** (medium). It shows in G-BR, it is what the series' middle
    part shows (tasks and plans cut for agents to code, in parallel waves), and it reads naturally in a
    Portuguese title. "claude code skills" is stronger but fits every part; keep it as a secondary term.
  - **code-to-merge: `code review com ia`** (medium-high). G-BR and B-BR both show it, and the post's center is the
    review loop that ends only on a clean round. "tdd claude code" goes in the description.
- **GEO questions:** "o que é spec driven development" (G-BR, B-BR); "como usar o claude code da melhor forma"
  (B-BR); "como fazer code review com ia" (G-BR); "o que é um prd" (B-BR).

### Corpus proposals (How this was built)

- Part 1, `how-this-was-built-idea-to-spec-*`: add one sentence or a heading naming the method: EN "This is
  spec-driven development: …" / PT "Isto é spec driven development (desenvolvimento orientado a especificação): …".
  The posts never say the name people search for.
- Part 2, `how-this-was-built-tasks-and-plans-*`: a question-form heading for "The plan: plan-task", for example
  EN "How is a task planned before any code?" / PT "Como uma tarefa é planejada antes do código?".
- Part 3, `how-this-was-built-code-to-merge-*`: the heading "The review loop" could become EN "The AI code review
  loop" / PT "O ciclo de code review com IA", which carries both languages' terms into the chunks the agent and
  answer engines quote.

---

## Series: How the site is evaluated (Como o site é avaliado)

What it covers: the eval harness of a RAG agent. Part 1: why, the eval set and its datasets. Part 2: the three metric
layers (retrieval, generation, end to end), gated and reported metrics. Part 3: the eval judge (four judgments,
pinned model, checked against André's labels). Part 4: corpus → ingest → activation only with a passing run.
Part 5: pre-release and nightly runs, alerts, spend. Part 6: reading the evals page. Part 7: model rounds (measuring
the free models' order in each chain).

### English

- **Seeds:** rag evaluation; llm evaluation; llm as a judge; llm evals; how to evaluate rag; how to evaluate llm;
  eval set; golden dataset; rag evaluation metrics; retrieval metrics; llm judge; llm regression testing;
  continuous evaluation llm; eval gate; evals dashboard; llm model comparison; how to evaluate a rag; how to
  evaluate an ai agent; what is llm as a judge; how to test llm applications; what is an eval set; llm release
  gate; llm evaluation in ci; nightly evals; model fallback chain; llm judge calibration; llm fallback.
- **Found (2026-12-16):**
  - "rag evaluation", "… metrics", "… frameworks", "… datasets", "… pipeline" (G-US, B-US: deep, head).
  - "how to evaluate a rag chatbot", "how to evaluate a rag system", "how to test a rag chatbot" (G-US). "how to
    evaluate rag performance", "how to evaluate a rag system" (B-US).
  - "rag evaluation datasets" (G-US) and "rag evaluation dataset" (B-US). "golden dataset for rag", "golden
    dataset for llm evaluation" (G-US, B-US). "eval set llm" (G-US, shallow).
  - "rag evaluation metrics", "… explained", "… ragas" (G-US, B-US). "retrieval metrics rag" (G-US, B-US).
  - "llm as a judge", "… for rag", "… paper" (G-US, B-US: deep; WS: arXiv and vendor docs). "llm judge
    calibration" (G-US) and "llm as a judge calibration" (B-US). "is llm as a judge reliable" (G-US).
  - "eval gates", "ai eval gates" (G-US). "eval gate" (B-US, completing to noise). "llm release gates" (G-US,
    shallow). "llm evaluation in ci" gives nothing relevant.
  - "llm regression testing", "… tools" (G-US). WS: Confident AI, Langfuse, DZone, dev.to. Winnable.
  - "llm evals dashboard", "ai evals dashboard", "openai evals dashboard" (G-US).
  - "llm fallback chaining", "llm fallback chain model", "free llm api fallback chain" (G-US). "llm fallback",
    "litellm fallback chain" (G-US, B-US).
- **Volume:** missing. Relative interest is in T7 (parts 1–5) and T8 (parts 6–7).
- **Chosen:**
  - **Series: `how to evaluate a rag chatbot`** (medium). It is the question the whole series answers, a GEO
    question in its own right (G-US), and long tail where "rag evaluation" is a head term held by vendors.
  - **1 eval-set: `rag evaluation dataset`** (high). Both engines, and true: the eval set is fixed question
    datasets with expected facts. "golden dataset" goes in the description.
  - **2 layers-and-metrics: `rag evaluation metrics`** (medium-high). Both engines, deep. Vendor docs hold the
    head, but personal blogs make the first page (WS), and this post's angle (three layers so a drop shows where it
    comes from) is its own.
  - **3 eval-judge: `llm judge calibration`** (high). Both engines, and the post's center: one pinned judge
    checked against André's own labels before it is adopted. "llm as a judge" itself is arXiv's.
  - **4 activation-gate: `eval gate`** (low). The best match ("eval gates", "ai eval gates" G-US) but a weak
    signal. The post is exactly an eval gate on a corpus release. Alternative for the text check: "llm release
    gates" (G-US, also weak).
  - **5 pre-release-and-nightly-runs: `llm regression testing`** (high). The post is two kinds of regression run (a
    gate before release, a nightly run that alerts), and WS shows a winnable page.
  - **6 reading-the-evals-page: `llm evals dashboard`** (medium). G-US shows it, and the post reads a real public
    evals dashboard.
  - **7 model-rounds: `llm fallback chain`** (medium). G-US shows it in "llm fallback chain model" and "free llm
    api fallback chain". The post is about measuring the order of each step's chain of free models.
- **GEO questions:** "how to evaluate a rag system" (G-US, B-US); "how to evaluate an ai agent" (G-US, B-US); "what
  is llm as a judge" (G-US, B-US); "is llm as a judge reliable" (G-US); "how to test a rag chatbot" (G-US); "what
  is an eval set" (G-US, B-US).

### Portuguese

- **Seeds:** avaliação de rag; como avaliar rag; avaliação de llm; llm como juiz; llm as a judge; evals llm; métricas
  rag; como avaliar agente de ia; evals; teste de regressão llm; dataset de avaliação; como avaliar um rag; o que é
  llm as a judge; como testar llm; o que são evals; avaliação de agentes de ia; avaliação de modelos de linguagem;
  evals de ia; testes de llm; juiz llm; golden dataset; métricas de avaliação; faithfulness; fallback llm;
  comparação de llm.
- **Found (2026-12-16):**
  - "avaliação de llm", "avaliação de llms", "avaliação de llm no brasil" (G-BR, B-BR).
  - "avaliação de rag", "como avaliar rag", "como avaliar um rag" and "métricas rag" all complete to *Ragnarok*
    (G-BR, B-BR). In Brazil, RAG evaluation is not searched with Portuguese words.
  - "golden dataset", "… for rag", "… llm" (G-BR, B-BR: deep). "dataset de avaliação" gives nothing.
  - "métricas de avaliação", "… machine learning", "… de modelos" (G-BR, B-BR).
  - "llm as a judge o que é", "… paper" (G-BR, B-BR). "llm como juiz" (G-BR, B-BR: it completes only to itself).
    "o que é llm as a judge" (G-BR).
  - "evals de ia", "evals de ia em portugues" (G-BR). "evals llm" (G-BR, B-BR). "o que são evals" (G-BR, alone).
  - "testes de llm", "testes de llms" (G-BR). "como testar llm" (G-BR). "teste de regressão llm" gives nothing,
    but "testes de regressão de software" and "o que é um teste de regressão" (B-BR) do.
  - "fallback llm", "llm fallback mechanism", "fallback llm model" (G-BR, B-BR).
  - "como avaliar agente de ia" and "avaliação de agentes de ia" give nothing on their own.
- **Volume:** missing. Relative interest is in T9 (parts 1–4) and T10 (parts 5–7).
- **Chosen:**
  - **Series: `avaliação de llm`** (medium-high). Both engines, a Portuguese phrase, true to the series (the
    agent's LLM steps measured), and "no brasil" shows local interest.
  - **1 eval-set: `golden dataset`** (high). Deep in both engines in Brazil, and it is what the eval set is (the
    fixed questions with their expected facts).
  - **2 layers-and-metrics: `métricas de avaliação`** (medium-high). Both engines (an ML term), and the post is the
    metrics by layer.
  - **3 eval-judge: `llm as a judge`** (medium-high). Brazilians search it in English ("o que é", G-BR), and the
    post answers whether the judge can be trusted. "llm como juiz" goes into the description, where the post's own
    Portuguese ("o juiz das evals") fits.
  - **4 activation-gate: `evals de ia`** (medium). G-BR shows it, and the post is about the evals as the gate
    between a corpus version and the live site.
  - **5 pre-release-and-nightly-runs: `teste de regressão`** (medium). B-BR shows "testes de regressão de
    software", and the nightly run is a regression test on the live site.
  - **6 reading-the-evals-page: `testes de llm`** (medium). G-BR shows it, and the post reads the page with the
    test results.
  - **7 model-rounds: `fallback llm`** (medium). Both engines, and the post is about ordering each step's chain.
- **GEO questions:** "o que é llm as a judge" (G-BR); "como testar llm" (G-BR); "o que são evals" (G-BR); "o que é
  um teste de regressão" (B-BR).

### Corpus proposals (How the site is evaluated)

- Part 1, `evals-the-eval-set-*`: the heading "Why the site is evaluated" could become a question an assistant
  is asked, EN "Why evaluate a RAG agent?" / PT "Por que avaliar um agente com RAG?". Add "golden dataset" once in
  "The eval set" section (EN and PT alike), since the two names mean the same thing.
- Part 3, `evals-the-eval-judge-*`: keep "Can the eval judge be trusted?" / "Dá para confiar no juiz das evals?",
  a question-form heading that answer engines quote. Name the method once: EN "an LLM-as-a-judge" / PT "um LLM
  como juiz (LLM as a judge)".
- Part 4, `evals-the-activation-gate-*`: the title's last words, "the activation gate", could read EN "an eval
  gate on every release" / PT "as evals como gate de cada versão". It's a title change, so it is the corpus task's
  call.
- Part 5, `evals-pre-release-and-nightly-runs-*`: name the kind of test once: EN "a regression test" / PT "um
  teste de regressão".

---

## Series: Reading the dashboard (Lendo o painel)

What it covers: the site's public dashboard (`/dash/`). Part 1: its five pages and where the data comes from. Part
2: activity (questions, latency, outcomes, topics, cited sources). Part 3: status, uptime, the active model chain,
budget and spend, average cost per answer. Part 4: a trace (claims, timeline, sources found) and the sources page.
Part 5: the defenses page (blocks per layer, false blocks, attack examples).

### English

- **Seeds:** llm observability; llm observability dashboard; ai agent dashboard; ai agent monitoring; llm tracing;
  llm trace; llm cost tracking; llm cost per request; llm fallback; prompt injection defense; prompt injection
  detection; llm guardrails; rag citations; public dashboard; how to monitor llm; how to prevent prompt injection;
  ai agent performance metrics; llm cost monitoring; llm trace viewer; prompt injection defense layers.
- **Found (2026-12-16):**
  - "llm observability", "… tools", "… dashboard" (G-US, B-US: deep, head). "llm observability dashboard example",
    "… template", "… github" (G-US). WS: vendor docs (PostHog, Datadog, Grafana) plus personal pages. The
    "example" angle is open.
  - "ai agent dashboard", "… examples" (G-US, B-US). "ai agent monitoring dashboard" (G-US, B-US).
  - "ai agent performance metrics" (G-US). "ai agent evaluation metrics" (B-US). "how to monitor llm in
    production" (G-US).
  - "llm cost tracking", "… tool", "… github" (G-US, B-US). "llm cost monitoring" (G-US). "llm cost per request"
    (G-US, shallow).
  - "llm traces", "llm trace viewer", "llm trace analysis", "llm trace visualization" (G-US). "llm tracing" (G-US,
    B-US: vendor-held).
  - "prompt injection defense", "… techniques" (G-US, B-US). "prompt injection defense layers explained" (G-US).
    "prompt injection detection in rag" (B-US). "how to prevent prompt injection in rag" (G-US). WS on layered
    defenses: arXiv, Real Python, Red Hat, dev.to.
  - "rag citations", "what is citation in rag" (G-US, B-US). "public dashboard" leads to government and BI
    dashboards (no fit).
- **Volume:** missing. Relative interest is in T11.
- **Chosen:**
  - **Series: `llm observability dashboard example`** (medium). G-US shows it, and the series is a real, public
    example to read. "llm observability dashboard" alone is vendor-held.
  - **1 reading-the-dashboard: `ai agent monitoring dashboard`** (high). Both engines, and the part is the tour of
    the dashboard's pages.
  - **2 overview-activity: `ai agent performance metrics`** (medium). G-US shows it, and the part covers
    questions, speed, outcomes and sources.
  - **3 overview-status: `llm cost tracking`** (high). Both engines, and the part is budget, daily spend and the
    average cost per answer.
  - **4 trace-and-sources: `llm trace viewer`** (medium). G-US shows it, and the part shows how to read one trace
    (claims, timeline, sources).
  - **5 defenses: `prompt injection defense layers`** (medium). G-US shows it, and the part shows what each defense
    layer blocked.
- **GEO questions:** "how to monitor llm in production" (G-US); "how to prevent prompt injection in rag" (G-US);
  "what is citation in rag" (B-US); "how much does an llm cost" (G-US, B-US).

### Portuguese

- **Seeds:** observabilidade llm; observabilidade de ia; monitoramento de llm; dashboard de ia; custo llm; custo de
  api de ia; prompt injection; o que é prompt injection; como evitar prompt injection; guardrails llm; rastreamento
  llm; como monitorar llm; observabilidade de agentes; custo de llm; custo por token; langsmith; tracing llm;
  segurança em llm; prompt injection rag; monitoramento de agentes de ia.
- **Found (2026-12-16):**
  - "observabilidade de agentes de ia" (G-BR, B-BR). "observabilidade llm", "observabilidade de llm com langfuse"
    (G-BR). "ferramentas de observabilidade de ia" (G-BR).
  - "monitoramento de agentes de ia" (G-BR). "monitoramento de llm(s)" (G-BR). "como monitorar llms" (G-BR).
  - "dashboard de ia" (G-BR, B-BR) and "dashboard agente de ia" (G-BR). Most of the completions are no-code or BI
    ("dashboard ia gratis", "excel dashboard ai").
  - "custo de llm", "custo de llm no brasil" (G-BR). "custo por token", "… claude", "… gemini" (G-BR, B-BR: deep;
    per token, where the dashboard shows per answer).
  - "tracing llm", "tracing llm calls", "tracing llm agents" (G-BR, B-BR). "rastreamento llm" is shallow and off
    the subject.
  - "prompt injection" in Brazil leads to legal news ("advogadas", "oab", "stj"). "como evitar prompt injection",
    "como evitar prompt injection rag" (G-BR). "o que é prompt injection em ia" (G-BR, B-BR). "prompt injection
    rag" (G-BR).
  - "guardrails llm" (G-BR, B-BR: English completions).
- **Volume:** missing. Relative interest is in T12.
- **Chosen:**
  - **Series: `observabilidade de agentes de ia`** (high). Both engines, Portuguese, and what the series is.
  - **1 reading-the-dashboard: `monitoramento de agentes de ia`** (medium). G-BR shows it, as the exact phrase,
    and the part tours the monitoring pages.
  - **2 overview-activity: `dashboard de ia`** (low). Both engines show it, but most searches mean no-code or BI
    dashboards. It is the closest Portuguese term for "a dashboard of an AI agent's activity". Alternative for the
    text check: "dashboard agente de ia" (G-BR), which is closer in meaning but reads awkwardly in a sentence.
  - **3 overview-status: `custo de llm`** (medium). G-BR shows it, and the part is about what the agent spends.
    "custo por token" is searched more, but the dashboard shows the cost per answer, not per token.
  - **4 trace-and-sources: `tracing llm`** (medium-high). Both engines, and it is the part's subject (one question's
    trace).
  - **5 defenses: `como evitar prompt injection`** (medium). G-BR shows it, and the part shows the defense layers
    that stop it. The bare "prompt injection" leads to legal news in Brazil.
- **GEO questions:** "o que é prompt injection em ia" (G-BR, B-BR); "como evitar prompt injection rag" (G-BR);
  "como monitorar llms" (G-BR).

### Corpus proposals (Reading the dashboard)

- The series' title "Reading the dashboard" / "Lendo o painel" doesn't say what the dashboard is of. Proposal for
  the corpus task: part 1's title EN "Reading the dashboard: monitoring an AI agent in public" / PT "Lendo o painel:
  o monitoramento de um agente de IA em público".
- Part 5, `dashboard-defenses-*`: a question-form heading before "Blocks per layer", for example EN "How is a prompt
  injection stopped?" / PT "Como uma prompt injection é barrada?".

---

## Series: Understanding the code (Entendendo o código)

What it covers: a code walkthrough with file and line references. Part 1: zorzo-api and a question's path (uv
workspace, FastAPI with Server-Sent Events, the LangGraph agent graph, hybrid retrieval in Postgres/pgvector,
the LiteLLM model gateway, verification and the answer cache, gate and guard). Part 2: tools, the ingest pipeline,
evals, the Django dashboard, the domain package, config and tests. Part 3: zorzo-site (static Astro build, the blog
from the corpus, the Three.js 3D brain, the interface, the edge).

### English

- **Seeds:** langgraph rag; langgraph agent; rag architecture; rag python; fastapi langgraph; langgraph fastapi
  streaming; rag ingestion pipeline; litellm fallback; astro three.js; hybrid search pgvector; rag codebase;
  langgraph rag agent example; astro three js; how does rag work.
- **Found (2026-12-16):**
  - "langgraph rag", "… agent", "… example", "… tutorial" (G-US, B-US: deep). "langgraph rag agent example",
    "… github", "… code", "… python" (G-US). WS: LangChain docs, then Medium, dev.to, GitHub repos.
  - "fastapi langgraph", "… streaming", "… template" (G-US, B-US). "langgraph fastapi streaming", "… response",
    "… example" (G-US).
  - "rag ingestion pipeline", "… architecture", "… github" (G-US, B-US).
  - "astro three.js", "… tutorial", "… documentation" (G-US). "astro three js" (B-US).
  - "hybrid search pgvector", "pgvector hybrid search bm25" (G-US, B-US). "litellm fallback chain" (G-US).
  - "rag architecture", "… diagram", "… explained" (G-US, B-US: head). "rag codebase" means RAG over a codebase,
    another subject.
- **Volume:** missing. Relative interest is in T13.
- **Chosen:**
  - **Series: `langgraph rag agent example`** (medium-high). G-US, with B-US close by, and the series is exactly a
    real one read file by file.
  - **1 request: `langgraph fastapi streaming`** (medium-high). G-US shows it, and the part is the question's path
    through FastAPI, its SSE stream and the LangGraph graph. "hybrid search pgvector" goes in the description.
  - **2 backend: `rag ingestion pipeline`** (medium). Both engines. It is the part's anchor (the ingest's gate,
    chunking, embedding and publishing), and the description names the tools, evals and dashboard.
  - **3 site: `astro three.js`** (medium). G-US and B-US both show it, and the part is the Astro static build with
    the Three.js brain. The term needs "Astro" and "Three.js" side by side in the title (for example "an Astro
    Three.js front").
- **GEO questions:** "how does rag work with vector database" (G-US); "how to evaluate rag retrieval" (G-US);
  "does pgvector support hybrid search" (B-US).

### Portuguese

- **Seeds:** langgraph; langgraph rag; arquitetura rag; rag python; rag com langgraph; pgvector; busca híbrida;
  fastapi; agente rag; rag com pgvector; rag com fastapi; fastapi streaming; astro three; ingestão de documentos; o
  que é rag; como funciona rag.
- **Found (2026-12-16):**
  - "langgraph rag", "… agent tutorial", "… example" (G-BR, B-BR). "rag langgraph", "rag com langgraph e python"
    (G-BR).
  - "rag com pgvector", "rag com pgvector é bom", "rag pgvector github" (G-BR). "pgvector o que é", "pgvector rag"
    (G-BR).
  - "rag fastapi", "rag com fastapi python" (G-BR). "fastapi streaming response sse" (G-BR, B-BR).
  - "ingestão de documentos", "… em pdf" (G-BR).
  - "arquitetura rag", "arquitetura rag llm" (G-BR, B-BR). "rag python" (G-BR, B-BR). "busca hibrida rag"
    (G-BR).
  - "astro threejs" (G-BR) and "astro three js" (B-BR): the same query as "astro three.js".
  - "o que é rag em ia", "como funciona rag ia" (G-BR, B-BR). The bare "o que é rag" goes mostly to *ragu*
    (a meat sauce).
- **Volume:** missing. Relative interest is in T14.
- **Chosen:**
  - **Series: `rag com langgraph`** (medium). G-BR shows it ("rag com langgraph e python"), it is a Portuguese
    phrase, and it is what the series reads.
  - **1 request: `rag com pgvector`** (medium). G-BR shows it, and the part's retrieval is hybrid search in one SQL
    query on pgvector and Postgres full text. FastAPI goes in the description.
  - **2 backend: `ingestão de documentos`** (medium). G-BR shows it, and the part's ingest turns the reviewed
    Markdown into a corpus version.
  - **3 site: `astro three.js`** (medium), the same term as in English. Brazilians search it in English (G-BR, B-BR,
    written without the dot).
- **GEO questions:** "o que é rag em ia" (G-BR, B-BR); "como funciona rag ia" (G-BR); "pgvector o que é" (G-BR).

### Corpus proposals (Understanding the code)

- Part 1, `understanding-the-code-request-*`: name the pattern once in the opening: EN "the path of a question
  through a RAG agent (retrieval-augmented generation)" / PT "o caminho de uma pergunta por um agente com RAG
  (retrieval-augmented generation)". Today the posts say "retrieval" but never "RAG".
- Part 2, `understanding-the-code-backend-*`: the heading "Ingest" could read EN "The ingest pipeline" / PT "O
  pipeline de ingestão de documentos".

---

## Lone post: how-the-site-works (Como o site funciona)

What it covers: the site in one post. An AI agent answers questions about André's work from documents he reviewed,
citing a source for every claim. Also: how the code is written, the stack and hosting, the path of a question,
claims and the judge, the answer cache, defenses and cost, failures, the models, and what is stored.

### English

- **Seeds:** ai resume chatbot; portfolio chatbot; chatbot about me; ai portfolio website; rag chatbot with
  citations; personal website ai assistant; grounded answers; how to stop llm hallucination; ai portfolio chatbot;
  chat with my resume; how to build an ai agent that answers questions; how to reduce llm hallucinations; how to
  build a portfolio chatbot.
- **Found (2026-12-16):**
  - "portfolio chatbot", "chatbot portfolio website", "ai portfolio chatbot" (G-US). "ai portfolio chatbot", "…
    free" (G-US).
  - "ai resume chatbot" (G-US). "chat with my resume ai" (G-US). WS for "ai resume chatbot rag portfolio": dev.to,
    Devpost, github.io pages and Hugging Face spaces, all personal projects. Winnable.
  - "rag chatbot with citations example" (G-US). "chatbot with rag github", "building a rag chatbot" (B-US).
  - "how to build an ai agent that answers questions on a website" (G-US).
  - "how to reduce llm hallucinations", "how to prevent llm hallucinations" (G-US, B-US).
  - "ai portfolio website" leads to portfolio builders, another intent.
- **Volume:** missing. Relative interest is in T15.
- **Chosen: `ai portfolio chatbot`** (medium). G-US shows it. It is what the site is to a visitor (a portfolio whose
  AI agent answers about the owner's work), the results are personal projects (WS), and it is the post that
  introduces the site. "rag chatbot with citations" goes in the description: the claims checked against their
  passages set this site apart.
- **GEO questions:** "how to build an ai agent that answers questions on a website" (G-US); "how to reduce llm
  hallucinations" (G-US, B-US); "how to build a portfolio chatbot with ai" (G-US). The subtitle should answer the
  first in one sentence.

### Portuguese

- **Seeds:** chatbot portfolio; portfolio com ia; chatbot currículo; site pessoal com ia; rag com citações;
  alucinação llm; chatbot rag; chatbot com rag; chatbot com ia para site; agente de ia que responde; como criar um
  chatbot com rag; como evitar alucinação.
- **Found (2026-12-16):**
  - "chatbot com rag" (G-BR, B-BR). "chatbot rag", "… python", "… tutorial" (G-BR, B-BR).
  - "chatbot portfolio", "chatbot portfolio website" (G-BR, English).
  - "portfólio com ia", "criar portfólio com ia" (G-BR): portfolio builders, another intent.
  - "agente de ia que responde perguntas" (G-BR).
  - "alucinação llm", "alucinações em llms" (G-BR, B-BR).
  - "chatbot currículo" points to the Lattes CV (academic). "rag com citações" means ABNT citations. Neither fits.
- **Volume:** missing. Relative interest is in T16.
- **Chosen: `chatbot com rag`** (medium-high). Both engines, a Portuguese phrase, and the post explains exactly such
  a chatbot (retrieval, claims with sources, the judge, the cache). "agente de ia que responde perguntas" goes in
  the description, matching the post's own words ("um agente de IA responde perguntas").
- **GEO questions:** "agente de ia que responde perguntas" (G-BR); "o que é um agente de ia" (G-BR, B-BR); "como
  evitar alucinações" (G-BR).

### Corpus proposals (how-the-site-works)

- First section "What the site is" / "O que é o site": add once EN "a RAG (retrieval-augmented generation) agent" /
  PT "um agente com RAG (retrieval-augmented generation)". The post that explains the architecture never names
  it, and the agent's own answer to "is this RAG?" would then rest on a passage.
- A question-form heading for the path of a question: EN "How does the agent answer a question?" / PT "Como o
  agente responde a uma pergunta?".

---

## Lone post: the round, 2026-12-07-free-models-round-1

What it covers: nine free models from three providers (Groq: gpt-oss-20b, gpt-oss-120b, qwen3.8-27b; Google AI
Studio: gemini-3.5-flash-lite, gemini-3.1-flash-lite, gemma-4-31b-it; OpenRouter: gemma-4-31b-it:free, ernie-5.5-flash,
openrouter/free), probed and measured per step (route, answer, judge), the order chosen per chain, the paid model
at the end, and caveats. Not corpus text: it lives in zorzo-site.

### English

- **Seeds:** free llm api; best free llm api; free llm models; groq free models; openrouter free models; gemini
  flash lite; gpt-oss-20b; llm fallback chain; free llm api comparison; best free llm api for rag; which free llm;
  how to choose an llm.
- **Found (2026-12-16):**
  - "free llm api", "… providers", "… for developers" (G-US, B-US: deep, head). "best free llm api", "… providers",
    "… 2026" (G-US, B-US).
  - "free llm api comparison", "… chart", "… test" (G-US). WS: OpenRouter's own blog, then dev.to posts and
    personal sites. Winnable for a measured comparison.
  - "groq free models", "… rate limit" (G-US, B-US). "openrouter free models", "… ranking", "… rate limit" (G-US,
    B-US). "gpt-oss-20b vs gpt-oss-120b" (G-US). "gemini flash lite free" (G-US, B-US).
  - "which free llm api is best" (G-US). "how to choose llm for rag" (G-US). "best llm for rag" (B-US).
- **Volume:** missing. Relative interest is in T8 and T15.
- **Chosen: `free llm api comparison`** (medium-high). G-US shows it, and the post is a measured comparison of free
  APIs (Groq, Google AI Studio, OpenRouter) on the same eval questions. "free llm api" alone is a head term, and
  "llm fallback chain" belongs to part 7 of the evals series.
- **GEO questions:** "which free llm api is best" (G-US); "how to choose llm for rag" (G-US); "gpt-oss-20b vs
  gpt-oss-120b" (G-US). The subtitle answers the first with the round's result.

### Portuguese

- **Seeds:** api de ia gratuita; llm gratuito; modelos gratuitos openrouter; groq api gratuita; melhor llm gratuito;
  gemini api gratuita; openrouter gratuito; groq gratuito; modelos de ia gratuitos; comparação de llm; qual llm
  gratuito; como escolher um llm.
- **Found (2026-12-16):**
  - "api de ia gratuita", "… ilimitada", "… para n8n", "existe api de ia gratuita", "melhor api de ia gratuita"
    (G-BR, B-BR: deep).
  - "llm gratuito", "llm gratuito api", "modelos llm gratuitos" (G-BR, B-BR).
  - "modelos gratuitos openrouter", "melhores modelos gratuitos openrouter" (G-BR, B-BR). "openrouter gratuito",
    "groq gratuito", "groq modelos gratuitos" (G-BR, B-BR). "gemini api gratuita" (G-BR, B-BR: deep).
  - "comparação de llms", "comparação de modelos llm" (G-BR, B-BR).
  - "qual a api de ia mais barata" (B-BR).
- **Volume:** missing. Relative interest is in T10 and T16.
- **Chosen: `api de ia gratuita`** (high). Deep in both engines in Brazil, including the question "existe api de
  ia gratuita". The post answers it with measurements across the three free APIs. The providers' names go in the
  description ("Groq, Google AI Studio e OpenRouter").
- **GEO questions:** "existe alguma api de ia gratuita" (G-BR, B-BR); "melhores modelos gratuitos openrouter"
  (G-BR); "qual a api de ia mais barata" (B-BR).

### Proposals (the round)

The round post is zorzo-site content, not corpus text, so a title change is in reach of this task's text step only
if the owner wants it. Proposed, for him to decide: EN "Which free models answer the questions: round 1, a free LLM
API comparison" (too long as an `h1`, so better kept as the search title only) and PT the same idea with "API de IA
gratuita". The `searchTitle` alone already carries the term.

---

## Not in this reading

- **Search Console** queries and positions exist only after launch. Their first reading joins this file in the
  post-launch records pull request (decision "The live site").
- **Trends' relative interest** is the owner's reading of the links above. Until then, every "Volume" line is
  missing.
- **A free assistant's web answers** for a few GEO questions (plan, "AI answers (GEO)") are optional, for the owner
  to paste. None were pasted by 2026-12-16.
