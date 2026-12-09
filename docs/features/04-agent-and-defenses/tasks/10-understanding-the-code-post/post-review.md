# F04-T10 post review (AC1, AC2)

## The commit reviewed

zorzo-api `cb919d9` on `feature/f04-t10-understanding-the-code`: the six files
`understanding-the-code-{request,backend,site}-{en,pt}.md` in `domains/zorzo/src/domain_zorzo/corpus/`, all with
`reviewed_by_owner: true` and `updated: 2026-12-09`.

**André's verdict, 2026-12-09:**

- **Portuguese, parts 1 to 3:** approved as written, read in full.
- **English, parts 1 to 3:** approved as the translation of the Portuguese he read.

After the review, merging `main` (F04-T14 moved `run_eval`) changed one reference in part 2, in both
languages, from `runner.py:711` to `runner.py:730`; the test's anchor check caught it.

None of the ten optional text changes recorded in `review-nits.md` (code review, round 2) was applied: André
kept the text.

**No interview questions or prepared answers** in any part: the six files hold only what the code does, where it
lives and why.

## Line references

The suite ran with `ZORZO_SITE_DIR` on zorzo-site `c8c5af3` (`main`, 2026-12-09):
`ZORZO_SITE_DIR=<zorzo-site checkout> pytest tests/ingest/test_corpus_posts.py`, 83 passed, none skipped. Every
reference row in the test's table, zorzo-api and zorzo-site alike, points at a line holding its anchor, and every
folder reference names a path that exists.

## Size

Each part opens whole within `get_document`'s cap (`CONTEXT_MAX_TOKENS` at the gateway's `CHARS_PER_TOKEN`),
checked by "every corpus post opens whole within get_document's cap". Chunk text, front matter excluded:

| Part | English | Portuguese |
| --- | --- | --- |
| 1, the request | about 2,164 tokens | about 2,267 tokens |
| 2, the backend | about 2,110 tokens | about 2,215 tokens |
| 3, the site | about 1,913 tokens | about 1,983 tokens |

## Coverage

**zorzo-api:**

| Part of the repository | Series section |
| --- | --- |
| `packages/core` | Part 1: Two repositories, one workspace; The agent graph; Retrieval; The model gateway; Verification and the answer cache; Gate and guard. Part 2: Tools; Ingest; Evals |
| `apps/api` | Part 1: The API app |
| `apps/dashboard` | Part 2: The dashboard |
| `apps/ingest` | Part 2: Ingest |
| `apps/evals` | Part 2: Evals |
| `domains/zorzo` | Part 2: The domain package |
| `config/`, `contracts/`, `infra/` | Part 2: Configuration, contracts and infrastructure |
| `tests/` | Part 2: Tests |

**zorzo-site** (zorzo-site LLD "2. Modules", plus the folders the plan names):

| Part of the repository | Series section |
| --- | --- |
| `astro.config.mjs`, `src/pages/`, `src/layouts/`, `src/i18n/`, `src/lib/zorzo-api.mjs` | Part 3: A static build |
| `src/content.config.ts`, `src/markdown/`, `src/lib/blog.mjs`, `src/components/` | Part 3: Content from the corpus, and the blog |
| `src/scripts/main.js`, `src/scripts/data/` | Part 3: Boot and data |
| `src/scripts/scene/`, `public/` (brain and entity data, fonts, poster) | Part 3: The brain |
| `src/scripts/ui/`, `src/scripts/i18n.js` | Part 3: The interface |
| `functions/`, `edge/`, `public/_routes.json`, `wrangler.toml` | Part 3: The edge |
| `tools/`, `tests/` | Part 3: Tools and tests |

Each section says what the part does, where it lives, the decisions behind it and their ADRs.

## Coverage of the removed `site-code-map` pair

Each section of `site-code-map-{en,pt}` (English shown; the Portuguese mirrors it), against the series section
that now carries its facts (decision 4).

| Removed section | Series section |
| --- | --- |
| Intro: two public MIT repositories | Part 1: Two repositories, one workspace |
| Intro: the brain follows a new corpus without a site build; the pages come from the site build a merged corpus change starts | Part 3: A static build; Boot and data |
| zorzo-api: a uv workspace, four apps in three images, one VPS behind the Tunnel | Part 1: Two repositories, one workspace; Part 2: Configuration, contracts and infrastructure |
| zorzo-api table: `packages/core/` | Part 1, every section from The agent graph on; Part 2: Tools, Ingest, Evals |
| zorzo-api table: `apps/api/`, `apps/dashboard/`, `apps/ingest/`, `apps/evals/` | Part 1: The API app; Part 2: The dashboard, Ingest, Evals |
| zorzo-api table: `domains/zorzo/`, and choosing a domain by `DOMAIN` | Part 2: The domain package; Part 1: Two repositories, one workspace |
| zorzo-api table: `config/`, `contracts/`, `infra/`, `tests/` | Part 2: Configuration, contracts and infrastructure; Tests |
| zorzo-api table: `docs/` | Part 2: Configuration, contracts and infrastructure |
| zorzo-site: Astro, one URL per language, Cloudflare Pages | Part 3: A static build |
| zorzo-site table: pages, components, layouts, content config, Markdown rules, i18n | Part 3: A static build; Content from the corpus, and the blog |
| zorzo-site table: `main.js`, `scene/`, `ui/`, `data/` | Part 3: Boot and data; The brain; The interface |
| zorzo-site table: `brain.json`, `entities.json`, vendored Three.js, the font | Part 3: The brain; Tools and tests |
| zorzo-site table: `functions/`, `edge/` | Part 3: The edge |
| zorzo-site table: `tools/`, `tests/` | Part 3: Tools and tests |
| The brain regions per document kind, the still image without WebGL or with reduced motion, the model's CC BY-SA credit | Part 3: The brain |

**Dropped:** the list of core adapters by vendor (Postgres and pgvector, Ollama, the rerankers, the injection
classifier, LiteLLM, LangSmith, Turnstile, gitleaks, Telegram) is no longer one sentence; each part names the
adapters its section uses, and Telegram appears only as "the alerter". André approved the series as written (2026-12-09).

## Sources

| Part · section | Drafted from |
| --- | --- |
| 1 · Two repositories, one workspace | LLD "1. Code structure"; HLD "5. Architecture"; ADRs 0010, 0011, 0012 |
| 1 · The API app | `apps/api/`; LLD "HTTP routes", "Stream events"; ADR 0005 |
| 1 · The agent graph | `rag_core/agent/graph.py`; LLD "6.3 Agent run"; ADRs 0001, 0006 |
| 1 · Retrieval | `rag_core/services/retrieval.py`; LLD "6.3 Agent run"; ADRs 0001, 0008, 0009, 0013 |
| 1 · The model gateway | `rag_core/services/gateway.py`, `config/models.yaml`; LLD "6.6 Circuit breaker", "6.8 Free quota"; ADRs 0007, 0016, 0017 |
| 1 · Verification and the answer cache | `services/verification.py`, `services/answer_cache.py`; LLD "6.4 Answer contract and verification", "6.9 Answer cache"; ADR 0014 |
| 1 · Gate and guard | `services/gate.py`, `services/guard.py`; LLD "6.2 Daily budget", "6.7 Rate limit", "Security" |
| 2 · Tools | `rag_core/tools.py`, `services/tool_loop.py`, `domain_zorzo/tools/`; LLD "1. Code structure", "6.5 Tools"; ADR 0006 |
| 2 · Ingest | `rag_core/ingest/`, `apps/ingest/`; LLD "6.1 Corpus version", "Published data"; ADRs 0010, 0013, 0020 |
| 2 · Evals | `rag_core/evals/`, `apps/evals/`; LLD "1. Code structure", "6.12 Eval run" |
| 2 · The dashboard | `apps/dashboard/`; LLD "Dashboard pages", "6.11 Retention"; ADR 0015 |
| 2 · The domain package | `domains/zorzo/`; LLD "1. Code structure"; ADR 0011 |
| 2 · Configuration, contracts and infrastructure | `config/`, `contracts/`, `infra/`; HLD "9. Deployment and environments"; ADRs 0018, 0019, 0020 |
| 2 · Tests | `tests/`, `tests/fakes/`; the "Testing decisions" of the F01–F04 specs |
| 3 · A static build | zorzo-site LLD "1. Stack", "2. Modules"; ADRs 0010, 0021 |
| 3 · Content from the corpus, and the blog | zorzo-site LLD "6. Corpus sections", "7. Blog" |
| 3 · Boot and data | zorzo-site LLD "2. Modules"; zorzo-api LLD "Published data" |
| 3 · The brain | zorzo-site LLD "3. Brain data", "4. Without 3D", "8. Assets and licenses" |
| 3 · The interface | zorzo-site LLD "2. Modules"; zorzo-api LLD "Front against the API" |
| 3 · The edge | zorzo-site LLD "9. Edge function"; ADRs 0018, 0019, 0020 |
| 3 · Tools and tests | zorzo-site LLD "5. Development data and tests" |

Every rule value the series states has a row in `tests/ingest/test_corpus_values.py` (F01-T18's rule): the one
value is "at most three tool calls" (`max_tool_calls`), in part 2.
