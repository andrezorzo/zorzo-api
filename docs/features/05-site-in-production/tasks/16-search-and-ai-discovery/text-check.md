# Text check for F05-T16

The search texts written from the keyword research ([keywords.md](keywords.md)), for the owner's check (plan,
decision "The texts, and the owner's text check"; AC5). Per page and language: the `<title>`, the description, the
primary term and, for a post, its related posts. A post's description **is** its summary: the subtitle under its
title, also its `og:description`, its `BlogPosting` description, its feed item and its `llms.txt` line. Verdicts go
in the table below: `accepted`, or the change wanted. A change is applied and shown again.

## Read first: what the research could not give

- **No search volumes.** The owner declined Google Keyword Planner (2026-12-16: it needs a Google Ads account), and
  Google Trends refused the automated read (HTTP 429), so no term has a volume. The terms rest on Google's and
  Bing's autocomplete (US for English, Brazil for Portuguese) and the first US results page. Google's and Bing's
  results pages ("People also ask", related searches) refused automated reads too.
- **Trends is the owner's to open.** `keywords.md`, "Volumes: missing", has links T1–T16 comparing each chosen
  term with its rivals over 12 months per country. A chosen term at 0 next to its rivals is the signal to rethink it
  here. A long-tail term often sits at 0 in Trends even though autocomplete shows it.
- **Confidence** per term is from `keywords.md` (high, medium, low). Two are **low**: `eval gate` (English, part 4
  of the evals series; alternative `llm release gates`) and `dashboard de ia` (Portuguese, part 2 of the dashboard
  series; alternative `dashboard agente de ia`).
- **Corpus text is untouched.** A post's `h1` title and body stay as they are; the search title is zorzo-site's
  own `searchTitle`. Title and heading proposals for the corpus are in `keywords.md`, for a later corpus task.

## What the checks already hold

`tests/build/real-content.test.mjs` (zorzo-site) passes on these texts: every title at most 60 characters, every
description at most 160, the primary term word for word in both (case aside), no primary term repeated within a
language, each post naming 1 to 3 related posts, and both lone posts named by another post. The build also fails
on a title or description that two pages of one language share. Only the owner judges whether a term is the right
one, whether a text reads well and is true to the post, and the card's look.

## Verdicts

The owner accepted every text as written, and the default card after its changes (2026-12-17).

| Page | English | Portuguese |
| --- | --- | --- |
| Default social card | accepted | accepted |
| Home | accepted | accepted |
| Blog index | accepted | accepted |
| Series: How this was built | accepted | accepted |
| Series: How the site is evaluated | accepted | accepted |
| Series: Reading the dashboard | accepted | accepted |
| Series: Understanding the code | accepted | accepted |
| Post: `how-the-site-works` | accepted | accepted |
| Post: `2026-12-07-free-models-round-1` | accepted | accepted |
| Post: `how-this-was-built-idea-to-spec` | accepted | accepted |
| Post: `how-this-was-built-tasks-and-plans` | accepted | accepted |
| Post: `how-this-was-built-code-to-merge` | accepted | accepted |
| Post: `evals-the-eval-set` | accepted | accepted |
| Post: `evals-layers-and-metrics` | accepted | accepted |
| Post: `evals-the-eval-judge` | accepted | accepted |
| Post: `evals-the-activation-gate` | accepted | accepted |
| Post: `evals-pre-release-and-nightly-runs` | accepted | accepted |
| Post: `evals-reading-the-evals-page` | accepted | accepted |
| Post: `evals-model-rounds` | accepted | accepted |
| Post: `reading-the-dashboard` | accepted | accepted |
| Post: `dashboard-overview-activity` | accepted | accepted |
| Post: `dashboard-overview-status` | accepted | accepted |
| Post: `dashboard-trace-and-sources` | accepted | accepted |
| Post: `dashboard-defenses` | accepted | accepted |
| Post: `understanding-the-code-request` | accepted | accepted |
| Post: `understanding-the-code-backend` | accepted | accepted |
| Post: `understanding-the-code-site` | accepted | accepted |

## Default social card

The `og:image` of every page without its own cover (home, blog index, series pages, 404): zorzo-site
`src/assets/og-default.png`, 1200 × 630: "André de Castro Zorzo" on one line and "zorzo.dev.br" on the left, the 3D
brain (a lossless capture, `tools/og-card/brain.png`) on the right over the home page's dark blue backdrop, and the
brain's CC BY-SA 4.0 credit small in a bottom corner (owner's choices, 2026-12-16; [decisions.md](decisions.md)).
One image for both languages; its alt text (`head.ogImageAlt`):

- English: André de Castro Zorzo and zorzo.dev.br beside a 3D brain made of points of light on a dark background
- Portuguese: André de Castro Zorzo e zorzo.dev.br ao lado de um cérebro 3D feito de pontos de luz num fundo escuro

## Home (`/`, `/pt/`)

`og:title` and `og:description` (`head.ogTitle`, `head.ogDescription`) don't change. The `Person` in the home page's
structured data takes its description from the description below.

**English**

- Title (60): André de Castro Zorzo · Senior Backend Engineer (Python, AI)
- Description (152): André de Castro Zorzo, senior backend engineer: Python, AWS, distributed systems, LLM integrations and MCP. Remote for US teams since 2006, from Brazil.
- Primary term: `andré de castro zorzo` (high)
- Job title (`Person`): Senior Backend Engineer
- Knows about (`Person`): Python, AWS, Distributed systems, Serverless APIs, AI agents, LLM integration, Retrieval-augmented generation (RAG), Model Context Protocol (MCP)
- `llms.txt` summary (the `>` line, English only in the file): André de Castro Zorzo is a senior backend engineer (Python, AWS, distributed systems, LLM integrations, MCP), remote for US teams since 2006. His site answers questions about his work with a RAG agent that cites a reviewed source for every claim; its blog tells how the site was built, evaluated and monitored, with its code explained.

**Portuguese**

- Title (58): André de Castro Zorzo · Engenheiro Backend Sênior (Python)
- Description (153): André de Castro Zorzo, desenvolvedor backend sênior: Python, AWS, sistemas distribuídos, integração com LLMs e MCP. Remoto para times dos EUA desde 2006.
- Primary term: `andré de castro zorzo` (high)
- Job title (`Person`): Engenheiro Backend Sênior
- Knows about (`Person`): Python, AWS, Sistemas distribuídos, APIs serverless, Agentes de IA, Integração com LLMs, Geração aumentada por recuperação (RAG), Model Context Protocol (MCP)
- `llms.summary` in Portuguese (kept in step; `llms.txt` shows the English one): André de Castro Zorzo é engenheiro backend sênior (Python, AWS, sistemas distribuídos, integração com LLMs, MCP), remoto para times dos EUA desde 2006. O site dele responde perguntas sobre o trabalho dele com um agente de RAG que cita uma fonte revisada para cada afirmação; o blog conta como o site foi feito, avaliado e monitorado, com o código explicado.

## Blog index (`/blog/`, `/pt/blog/`)

Its description is also the feeds' channel description.

**English**

- Title (54): RAG in production: build notes · André de Castro Zorzo
- Description (149): Build notes of a RAG in production: how an AI agent that answers questions about my work was built, evaluated and monitored, with its code explained.
- Primary term: `rag in production` (medium-high)

**Portuguese**

- Title (59): RAG na prática: notas de construção · André de Castro Zorzo
- Description (138): RAG na prática: como foi feito, avaliado e monitorado um agente de IA que responde perguntas sobre o meu trabalho, com o código explicado.
- Primary term: `rag na prática` (medium)

## Series pages

### How this was built / Como este site foi feito (`/blog/series/how-this-was-built/`)

**English**

- Title (52): Spec driven development with Claude Code, end to end
- Description (150): Spec driven development with Claude Code on a real project: from the product brief and the spec to tasks, plans, tests, the review loop and the merge.
- Primary term: `spec driven development with claude code` (high)

**Portuguese**

- Title (49): Como este site foi feito: spec driven development
- Description (142): Spec driven development com Claude Code num projeto real: do product brief e da spec às tarefas, aos planos, aos testes, à revisão e ao merge.
- Primary term: `spec driven development` (high)

### How the site is evaluated / Como o site é avaliado (`/blog/series/how-the-site-is-evaluated/`)

**English**

- Title (55): How to evaluate a RAG chatbot: the evals of a live site
- Description (152): How to evaluate a RAG chatbot before and after release: an eval set, metrics in three layers, a checked judge, a gate on every version and nightly runs.
- Primary term: `how to evaluate a rag chatbot` (medium)

**Portuguese**

- Title (59): Avaliação de LLM num agente com RAG: como o site é avaliado
- Description (154): Avaliação de LLM num site no ar: o eval set, métricas em três camadas, um juiz conferido com rótulos humanos, o gate de cada versão e as rodadas noturnas.
- Primary term: `avaliação de llm` (medium-high)

### Reading the dashboard / Lendo o painel (`/blog/series/reading-the-dashboard/`)

**English**

- Title (57): An LLM observability dashboard example, read page by page
- Description (141): A public LLM observability dashboard example: an AI agent's questions, latency, spend, traces and defenses, and where each figure comes from.
- Primary term: `llm observability dashboard example` (medium)

**Portuguese**

- Title (59): Lendo o painel: observabilidade de agentes de IA em público
- Description (153): Observabilidade de agentes de IA num painel público: perguntas, tempo de resposta, gastos, traces e defesas de um agente real, e de onde vem cada número.
- Primary term: `observabilidade de agentes de ia` (high)

### Understanding the code / Entendendo o código (`/blog/series/understanding-the-code/`)

**English**

- Title (48): A LangGraph RAG agent example, read file by file
- Description (157): A LangGraph RAG agent example, read in its code: FastAPI, hybrid search on pgvector, the ingest, the evals and an Astro front, with file and line references.
- Primary term: `langgraph rag agent example` (medium-high)

**Portuguese**

- Title (59): Entendendo o código: RAG com LangGraph, arquivo por arquivo
- Description (155): RAG com LangGraph em dois repositórios públicos: FastAPI, busca híbrida no pgvector, o ingest, as evals e uma frente em Astro, com arquivo e linha citados.
- Primary term: `rag com langgraph` (medium)

## Posts

### Lone posts

#### `how-the-site-works`

**English** · the post's own title (`h1`, unchanged): How the site works

- Search title (56): How the site works: an AI portfolio chatbot with sources
- Summary and description (142): This AI portfolio chatbot is a RAG agent: it answers questions about André's work from documents he reviewed, citing a source for every claim.
- Primary term: `ai portfolio chatbot` (medium)
- Related posts: How this was built: from idea to spec (`how-this-was-built-idea-to-spec`); Understanding the code, part 1: zorzo-api and the path of a question (`understanding-the-code-request`); Reading the dashboard (`reading-the-dashboard`)

**Portuguese** · the post's own title (`h1`, unchanged): Como o site funciona

- Search title (56): Como o site funciona: um chatbot com RAG que cita fontes
- Summary and description (155): Um chatbot com RAG: um agente de IA responde perguntas sobre o trabalho do André a partir de documentos que ele revisou, com uma fonte para cada afirmação.
- Primary term: `chatbot com rag` (medium-high)
- Related posts: Como este site foi feito: da ideia à spec (`how-this-was-built-idea-to-spec`); Entendendo o código, parte 1: o zorzo-api e o caminho de uma pergunta (`understanding-the-code-request`); Lendo o painel (`reading-the-dashboard`)

#### `2026-12-07-free-models-round-1`

**English** · the post's own title (`h1`, unchanged): Which free models answer the questions: round 1

- Search title (58): Free LLM API comparison: nine models, three steps, round 1
- Summary and description (149): A free LLM API comparison on real eval questions: nine models from Groq, Google AI Studio and OpenRouter, and Groq's gpt-oss models lead every chain.
- Primary term: `free llm api comparison` (medium-high)
- Related posts: How the site is evaluated, part 7: model rounds (`evals-model-rounds`); The dashboard overview: status and budget (`dashboard-overview-status`); How the site works (`how-the-site-works`)

**Portuguese** · the post's own title (`h1`, unchanged): Quais modelos gratuitos respondem às perguntas: rodada 1

- Search title (55): Qual API de IA gratuita responde às perguntas: rodada 1
- Summary and description (147): Uma API de IA gratuita dá conta? Nove modelos do Groq, do Google AI Studio e do OpenRouter medidos nas evals; os gpt-oss do Groq abrem cada cadeia.
- Primary term: `api de ia gratuita` (high)
- Related posts: Como o site é avaliado, parte 7: rodadas de modelos (`evals-model-rounds`); A visão geral do painel: status e orçamento (`dashboard-overview-status`); Como o site funciona (`how-the-site-works`)

### How this was built

#### `how-this-was-built-idea-to-spec`

**English** · the post's own title (`h1`, unchanged): How this was built: from idea to spec

- Search title (57): From idea to spec: the brief, a Claude Code PRD, the spec
- Summary and description (156): Before any code: the product brief, the HLD and LLD, a Claude Code PRD for each feature, its stress test, and the spec, each one written with its own skill.
- Primary term: `claude code prd` (medium)
- Related posts: How the site works (`how-the-site-works`); Understanding the code, part 1: zorzo-api and the path of a question (`understanding-the-code-request`)

**Portuguese** · the post's own title (`h1`, unchanged): Como este site foi feito: da ideia à spec

- Search title (46): Da ideia à spec: product brief, PRD, HLD e LLD
- Summary and description (151): Antes de qualquer código: o product brief, a arquitetura em HLD e LLD, um PRD por funcionalidade, o grilling e a spec, cada um escrito com a sua skill.
- Primary term: `hld e lld` (medium)
- Related posts: Como o site funciona (`how-the-site-works`); Entendendo o código, parte 1: o zorzo-api e o caminho de uma pergunta (`understanding-the-code-request`)

#### `how-this-was-built-tasks-and-plans`

**English** · the post's own title (`h1`, unchanged): How this was built: tasks and plans

- Search title (59): Claude Code planning: tasks, parallel waves, approved plans
- Summary and description (150): Claude Code planning in files: a spec cut into tasks, planned in parallel waves, each plan approved by André and committed before any code is written.
- Primary term: `claude code planning` (medium-high)
- Related posts: How the site works (`how-the-site-works`); Understanding the code, part 2: zorzo-api's tools, ingest, evals and dashboard (`understanding-the-code-backend`)

**Portuguese** · the post's own title (`h1`, unchanged): Como este site foi feito: tarefas e planos

- Search title (47): Tarefas e planos: programação com agentes de IA
- Summary and description (150): Na programação com agentes de IA, o plano vem antes do código: a spec vira tarefas, planejadas em ondas paralelas, e cada plano é aprovado pelo André.
- Primary term: `programação com agentes de ia` (medium)
- Related posts: Como o site funciona (`how-the-site-works`); Entendendo o código, parte 2: ferramentas, ingest, evals e dashboard do zorzo-api (`understanding-the-code-backend`)

#### `how-this-was-built-code-to-merge`

**English** · the post's own title (`h1`, unchanged): How this was built: from code to merge

- Search title (57): From code to merge: Claude Code TDD and an AI review loop
- Summary and description (130): A task from plan to merge: Claude Code TDD, a review loop that ends only on a clean round, and a merge André decides by risk tier.
- Primary term: `claude code tdd` (high)
- Related posts: How the site is evaluated, part 4: from a new corpus to the live site, the activation gate (`evals-the-activation-gate`); Understanding the code, part 2: zorzo-api's tools, ingest, evals and dashboard (`understanding-the-code-backend`); How the site works (`how-the-site-works`)

**Portuguese** · the post's own title (`h1`, unchanged): Como este site foi feito: do código ao merge

- Search title (44): Do código ao merge: TDD e code review com IA
- Summary and description (140): Uma tarefa do plano ao merge: TDD com Claude Code, code review com IA até uma rodada limpa, e o merge que o André decide por faixa de risco.
- Primary term: `code review com ia` (medium-high)
- Related posts: Como o site é avaliado, parte 4: de um corpus novo ao site no ar, o gate de ativação (`evals-the-activation-gate`); Entendendo o código, parte 2: ferramentas, ingest, evals e dashboard do zorzo-api (`understanding-the-code-backend`); Como o site funciona (`how-the-site-works`)

### How the site is evaluated

#### `evals-the-eval-set`

**English** · the post's own title (`h1`, unchanged): How the site is evaluated, part 1: what is measured, the eval set

- Search title (51): A RAG evaluation dataset: what is measured, and how
- Summary and description (158): No change reaches visitors without a measured comparison: the RAG evaluation dataset, from golden questions to attacks and conversations, and how a case runs.
- Primary term: `rag evaluation dataset` (high)
- Related posts: How the site works (`how-the-site-works`); The dashboard's defenses page (`dashboard-defenses`)

**Portuguese** · the post's own title (`h1`, unchanged): Como o site é avaliado, parte 1: o que é medido, o eval set

- Search title (49): Golden dataset e eval set: o que é medido no site
- Summary and description (146): Nenhuma mudança chega aos visitantes sem comparação medida: o eval set, do golden dataset às perguntas fora do corpus, aos ataques e às conversas.
- Primary term: `golden dataset` (high)
- Related posts: Como o site funciona (`how-the-site-works`); A página de defesas do painel (`dashboard-defenses`)

#### `evals-layers-and-metrics`

**English** · the post's own title (`h1`, unchanged): How the site is evaluated, part 2: layers and metrics

- Search title (57): RAG evaluation metrics in three layers, gated or reported
- Summary and description (146): RAG evaluation metrics in three layers, retrieval, generation and end to end, so a drop shows where it comes from; each one measured per language.
- Primary term: `rag evaluation metrics` (medium-high)
- Related posts: How the site is evaluated, part 6: reading the evals page (`evals-reading-the-evals-page`); How the site works (`how-the-site-works`)

**Portuguese** · the post's own title (`h1`, unchanged): Como o site é avaliado, parte 2: camadas e métricas

- Search title (47): Métricas de avaliação de um RAG em três camadas
- Summary and description (137): Métricas de avaliação em três camadas, busca, geração e ponta a ponta, para que uma queda mostre de onde vem; cada uma medida por língua.
- Primary term: `métricas de avaliação` (medium-high)
- Related posts: Como o site é avaliado, parte 6: como ler a página de evals (`evals-reading-the-evals-page`); Como o site funciona (`how-the-site-works`)

#### `evals-the-eval-judge`

**English** · the post's own title (`h1`, unchanged): How the site is evaluated, part 3: the eval judge

- Search title (53): LLM judge calibration: can the eval judge be trusted?
- Summary and description (155): LLM judge calibration in practice: one pinned eval judge, adopted only if it agrees with at least 90% of André's own labels, never changed with the models.
- Primary term: `llm judge calibration` (high)
- Related posts: How the site works (`how-the-site-works`); The trace of an answer and the sources page (`dashboard-trace-and-sources`)

**Portuguese** · the post's own title (`h1`, unchanged): Como o site é avaliado, parte 3: o juiz das evals

- Search title (50): LLM as a judge: dá para confiar no juiz das evals?
- Summary and description (158): LLM as a judge na prática: um juiz das evals fixo, adotado só se concordar com 90% ou mais dos rótulos do próprio André, e nunca trocado junto com os modelos.
- Primary term: `llm as a judge` (medium-high)
- Related posts: Como o site funciona (`how-the-site-works`); O trace de uma resposta e a página de fontes (`dashboard-trace-and-sources`)

#### `evals-the-activation-gate`

**English** · the post's own title (`h1`, unchanged): How the site is evaluated, part 4: from a new corpus to the live site, the activation gate

- Search title (55): An eval gate on every release: from corpus to live site
- Summary and description (150): How André's documents become the live corpus: the ingest checks and embeds them, and an eval gate lets a new version go live only after a passing run.
- Primary term: `eval gate` (low)
- Related posts: Understanding the code, part 2: zorzo-api's tools, ingest, evals and dashboard (`understanding-the-code-backend`); How this was built: from code to merge (`how-this-was-built-code-to-merge`)

**Portuguese** · the post's own title (`h1`, unchanged): Como o site é avaliado, parte 4: de um corpus novo ao site no ar, o gate de ativação

- Search title (51): Evals de IA como gate: do corpus novo ao site no ar
- Summary and description (148): Como os documentos do André viram o corpus no ar: o ingest checa e gera os embeddings, e as evals de IA são o gate que só ativa uma versão aprovada.
- Primary term: `evals de ia` (medium)
- Related posts: Entendendo o código, parte 2: ferramentas, ingest, evals e dashboard do zorzo-api (`understanding-the-code-backend`); Como este site foi feito: do código ao merge (`how-this-was-built-code-to-merge`)

#### `evals-pre-release-and-nightly-runs`

**English** · the post's own title (`h1`, unchanged): How the site is evaluated, part 5: two kinds of run, pre-release and nightly

- Search title (55): LLM regression testing: a pre-release and a nightly run
- Summary and description (152): LLM regression testing in two runs: a pre-release run that decides whether a version goes live, and a nightly run on the live site that can alert André.
- Primary term: `llm regression testing` (high)
- Related posts: Understanding the code, part 2: zorzo-api's tools, ingest, evals and dashboard (`understanding-the-code-backend`); The dashboard overview: status and budget (`dashboard-overview-status`)

**Portuguese** · the post's own title (`h1`, unchanged): Como o site é avaliado, parte 5: dois tipos de rodada, pré-lançamento e noturna

- Search title (59): Teste de regressão de LLM: antes do lançamento e toda noite
- Summary and description (157): Dois tipos de teste de regressão: uma rodada antes do lançamento, que decide se a versão vai ao ar, e uma toda noite no site no ar, que pode alertar o André.
- Primary term: `teste de regressão` (medium)
- Related posts: Entendendo o código, parte 2: ferramentas, ingest, evals e dashboard do zorzo-api (`understanding-the-code-backend`); A visão geral do painel: status e orçamento (`dashboard-overview-status`)

#### `evals-reading-the-evals-page`

**English** · the post's own title (`h1`, unchanged): How the site is evaluated, part 6: reading the evals page

- Search title (55): Reading an LLM evals dashboard: runs, metrics, failures
- Summary and description (158): How to read a public LLM evals dashboard: the run behind the live version, its metrics by layer and language, the nightly results, the trend and the failures.
- Primary term: `llm evals dashboard` (medium)
- Related posts: Reading the dashboard (`reading-the-dashboard`); The dashboard's defenses page (`dashboard-defenses`)

**Portuguese** · the post's own title (`h1`, unchanged): Como o site é avaliado, parte 6: como ler a página de evals

- Search title (52): Testes de LLM em público: como ler a página de evals
- Summary and description (143): Os testes de LLM em público: a rodada que pôs a versão no ar, as métricas por camada e língua, os resultados noturnos, a tendência e as falhas.
- Primary term: `testes de llm` (medium)
- Related posts: Lendo o painel (`reading-the-dashboard`); A página de defesas do painel (`dashboard-defenses`)

#### `evals-model-rounds`

**English** · the post's own title (`h1`, unchanged): How the site is evaluated, part 7: model rounds

- Search title (58): Model rounds: measuring the order of an LLM fallback chain
- Summary and description (155): Each step's LLM fallback chain runs free models first and a paid one last; a model round measures their order instead of guessing, one candidate at a time.
- Primary term: `llm fallback chain` (medium)
- Related posts: Which free models answer the questions: round 1 (`2026-12-07-free-models-round-1`); The dashboard overview: status and budget (`dashboard-overview-status`); Understanding the code, part 1: zorzo-api and the path of a question (`understanding-the-code-request`)

**Portuguese** · the post's own title (`h1`, unchanged): Como o site é avaliado, parte 7: rodadas de modelos

- Search title (51): Rodadas de modelos: a ordem do fallback LLM, medida
- Summary and description (142): No fallback LLM de cada etapa, os modelos gratuitos vêm primeiro e um pago por último; uma rodada de modelos mede essa ordem em vez de chutar.
- Primary term: `fallback llm` (medium)
- Related posts: Quais modelos gratuitos respondem às perguntas: rodada 1 (`2026-12-07-free-models-round-1`); A visão geral do painel: status e orçamento (`dashboard-overview-status`); Entendendo o código, parte 1: o zorzo-api e o caminho de uma pergunta (`understanding-the-code-request`)

### Reading the dashboard

#### `reading-the-dashboard`

**English** · the post's own title (`h1`, unchanged): Reading the dashboard

- Search title (58): An AI agent monitoring dashboard in public: its five pages
- Summary and description (146): A public AI agent monitoring dashboard: its five pages, what each one shows, and why every figure is a row the API, the evals or the ingest wrote.
- Primary term: `ai agent monitoring dashboard` (high)
- Related posts: How the site is evaluated, part 6: reading the evals page (`evals-reading-the-evals-page`); How the site works (`how-the-site-works`); Understanding the code, part 2: zorzo-api's tools, ingest, evals and dashboard (`understanding-the-code-backend`)

**Portuguese** · the post's own title (`h1`, unchanged): Lendo o painel

- Search title (51): O monitoramento de agentes de IA num painel público
- Summary and description (154): Monitoramento de agentes de IA em público: as cinco páginas do painel, o que cada uma mostra e de onde vem cada número, gravado pela API, evals ou ingest.
- Primary term: `monitoramento de agentes de ia` (medium)
- Related posts: Como o site é avaliado, parte 6: como ler a página de evals (`evals-reading-the-evals-page`); Como o site funciona (`how-the-site-works`); Entendendo o código, parte 2: ferramentas, ingest, evals e dashboard do zorzo-api (`understanding-the-code-backend`)

#### `dashboard-overview-activity`

**English** · the post's own title (`h1`, unchanged): The dashboard overview: activity

- Search title (56): AI agent performance metrics: questions, speed, outcomes
- Summary and description (151): The AI agent performance metrics on the overview: how much it is asked, how fast it answers, how each question ends, its topics and most cited sources.
- Primary term: `ai agent performance metrics` (medium)
- Related posts: How the site works (`how-the-site-works`); The trace of an answer and the sources page (`dashboard-trace-and-sources`)

**Portuguese** · the post's own title (`h1`, unchanged): A visão geral do painel: atividade

- Search title (56): Dashboard de IA: perguntas, tempo e resultados do agente
- Summary and description (154): Um dashboard de IA lido por partes: quantas perguntas o agente recebe, com que rapidez responde, como cada uma termina, os temas e as fontes mais citadas.
- Primary term: `dashboard de ia` (low)
- Related posts: Como o site funciona (`how-the-site-works`); O trace de uma resposta e a página de fontes (`dashboard-trace-and-sources`)

#### `dashboard-overview-status`

**English** · the post's own title (`h1`, unchanged): The dashboard overview: status and budget

- Search title (55): LLM cost tracking: status, model chain and daily budget
- Summary and description (132): LLM cost tracking in public: whether the agent can answer now, with which models, and its paid spend against a daily cap of US$0.10.
- Primary term: `llm cost tracking` (high)
- Related posts: Which free models answer the questions: round 1 (`2026-12-07-free-models-round-1`); How the site is evaluated, part 7: model rounds (`evals-model-rounds`)

**Portuguese** · the post's own title (`h1`, unchanged): A visão geral do painel: status e orçamento

- Search title (58): Custo de LLM: status, cadeia de modelos e orçamento diário
- Summary and description (132): O custo de LLM à vista: se o agente consegue responder agora, com quais modelos, e o gasto pago diante de um teto diário de US$0,10.
- Primary term: `custo de llm` (medium)
- Related posts: Quais modelos gratuitos respondem às perguntas: rodada 1 (`2026-12-07-free-models-round-1`); Como o site é avaliado, parte 7: rodadas de modelos (`evals-model-rounds`)

#### `dashboard-trace-and-sources`

**English** · the post's own title (`h1`, unchanged): The trace of an answer and the sources page

- Search title (49): An LLM trace viewer: claims, timeline and sources
- Summary and description (144): Every question leaves a trace; this LLM trace viewer shows its claims and verdicts, each step's time and cost, and the sources the search found.
- Primary term: `llm trace viewer` (medium)
- Related posts: How the site works (`how-the-site-works`); Understanding the code, part 1: zorzo-api and the path of a question (`understanding-the-code-request`)

**Portuguese** · the post's own title (`h1`, unchanged): O trace de uma resposta e a página de fontes

- Search title (56): Tracing LLM de uma resposta: afirmações, etapas e fontes
- Summary and description (152): Tracing LLM em público: toda pergunta deixa um trace, com as afirmações e seus vereditos, o tempo e o custo de cada etapa e as fontes que a busca achou.
- Primary term: `tracing llm` (medium-high)
- Related posts: Como o site funciona (`how-the-site-works`); Entendendo o código, parte 1: o zorzo-api e o caminho de uma pergunta (`understanding-the-code-request`)

#### `dashboard-defenses`

**English** · the post's own title (`h1`, unchanged): The dashboard's defenses page

- Search title (54): Prompt injection defense layers, and what they blocked
- Summary and description (153): The prompt injection defense layers: what each one blocked on the live site and, in the tests, the attacks and how often harmless questions were blocked.
- Primary term: `prompt injection defense layers` (medium)
- Related posts: How the site works (`how-the-site-works`); How the site is evaluated, part 1: what is measured, the eval set (`evals-the-eval-set`); Understanding the code, part 1: zorzo-api and the path of a question (`understanding-the-code-request`)

**Portuguese** · the post's own title (`h1`, unchanged): A página de defesas do painel

- Search title (54): Como evitar prompt injection: o que cada camada barrou
- Summary and description (153): Como evitar prompt injection em camadas: o que cada defesa barrou no site no ar e, nos testes, os ataques e as perguntas inofensivas barradas por engano.
- Primary term: `como evitar prompt injection` (medium)
- Related posts: Como o site funciona (`how-the-site-works`); Como o site é avaliado, parte 1: o que é medido, o eval set (`evals-the-eval-set`); Entendendo o código, parte 1: o zorzo-api e o caminho de uma pergunta (`understanding-the-code-request`)

### Understanding the code

#### `understanding-the-code-request`

**English** · the post's own title (`h1`, unchanged): Understanding the code, part 1: zorzo-api and the path of a question

- Search title (51): LangGraph FastAPI streaming: the path of a question
- Summary and description (150): A question's path through a RAG agent's code: LangGraph FastAPI streaming over SSE, hybrid search on pgvector, the model gateway and the claim checks.
- Primary term: `langgraph fastapi streaming` (medium-high)
- Related posts: How the site works (`how-the-site-works`); The trace of an answer and the sources page (`dashboard-trace-and-sources`); How the site is evaluated, part 7: model rounds (`evals-model-rounds`)

**Portuguese** · the post's own title (`h1`, unchanged): Entendendo o código, parte 1: o zorzo-api e o caminho de uma pergunta

- Search title (55): O caminho de uma pergunta: RAG com pgvector e LangGraph
- Summary and description (160): Uma pergunta pelo código de um RAG com pgvector: o streaming no FastAPI, o grafo do LangGraph, a busca híbrida numa só consulta SQL e a checagem das afirmações.
- Primary term: `rag com pgvector` (medium)
- Related posts: Como o site funciona (`how-the-site-works`); O trace de uma resposta e a página de fontes (`dashboard-trace-and-sources`); Como o site é avaliado, parte 7: rodadas de modelos (`evals-model-rounds`)

#### `understanding-the-code-backend`

**English** · the post's own title (`h1`, unchanged): Understanding the code, part 2: zorzo-api's tools, ingest, evals and dashboard

- Search title (54): A RAG ingestion pipeline, evals and dashboard, in code
- Summary and description (153): The RAG ingestion pipeline in code, from reviewed Markdown to a corpus version, plus the tool loop, the eval harness, the Django dashboard and the tests.
- Primary term: `rag ingestion pipeline` (medium)
- Related posts: How the site is evaluated, part 4: from a new corpus to the live site, the activation gate (`evals-the-activation-gate`); How the site is evaluated, part 1: what is measured, the eval set (`evals-the-eval-set`); Reading the dashboard (`reading-the-dashboard`)

**Portuguese** · the post's own title (`h1`, unchanged): Entendendo o código, parte 2: ferramentas, ingest, evals e dashboard do zorzo-api

- Search title (51): Ingestão de documentos, evals e dashboard no código
- Summary and description (157): A ingestão de documentos no código, do Markdown revisado a uma versão do corpus, e também o laço de ferramentas, as evals, o dashboard em Django e os testes.
- Primary term: `ingestão de documentos` (medium)
- Related posts: Como o site é avaliado, parte 4: de um corpus novo ao site no ar, o gate de ativação (`evals-the-activation-gate`); Como o site é avaliado, parte 1: o que é medido, o eval set (`evals-the-eval-set`); Lendo o painel (`reading-the-dashboard`)

#### `understanding-the-code-site`

**English** · the post's own title (`h1`, unchanged): Understanding the code, part 3: zorzo-site, the front

- Search title (57): An Astro Three.js front: the static site and its 3D brain
- Summary and description (152): zorzo-site in code: a static Astro Three.js front, with the blog built from the corpus, the 3D brain, the question box and the edge on Cloudflare Pages.
- Primary term: `astro three.js` (medium)
- Related posts: How the site works (`how-the-site-works`); How the site is evaluated, part 4: from a new corpus to the live site, the activation gate (`evals-the-activation-gate`)

**Portuguese** · the post's own title (`h1`, unchanged): Entendendo o código, parte 3: o zorzo-site, a frente

- Search title (60): Uma frente em Astro Three.js: o site estático e o cérebro 3D
- Summary and description (152): O zorzo-site no código: um site estático em Astro Three.js, com o blog feito do corpus, o cérebro 3D, a caixa de pergunta e a borda no Cloudflare Pages.
- Primary term: `astro three.js` (medium)
- Related posts: Como o site funciona (`how-the-site-works`); Como o site é avaliado, parte 4: de um corpus novo ao site no ar, o gate de ativação (`evals-the-activation-gate`)

## Where the texts differ from keywords.md's suggested wording

The chosen terms are all `keywords.md`'s. Its suggested wording changed in three places:

- Home, English title: the suggested "André de Castro Zorzo · Senior Backend Engineer (Python, AWS, AI)" is 65
  characters, over the 60 limit, so AWS moved to the description.
- Home, Portuguese: the title keeps the site's *Engenheiro Backend Sênior* (the `Person`'s job title), and the
  description says *desenvolvedor backend sênior*, the form Brazil searches.
- Blog index, English title: "RAG in production: build notes · André de Castro Zorzo" instead of the suggested
  "Blog · RAG in production, built and measured · …", which didn't fit in 60 with the name.

The round post's `h1` stays "Which free models answer the questions: round 1": `keywords.md`'s proposal to retitle
it is the owner's call, and the search title already carries the term.
