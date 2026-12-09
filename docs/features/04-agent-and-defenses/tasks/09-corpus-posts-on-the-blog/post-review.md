# F04-T09 post review (AC6)

## The commit reviewed

zorzo-api `ac889fe` on `feature/f04-t09-corpus-posts`: `how-the-site-works-en.md` and `how-the-site-works-pt.md`
in `domains/zorzo/src/domain_zorzo/corpus/`, both with `reviewed_by_owner: true` and `updated: 2026-12-09`.

**André's verdict, 2026-12-09:**

- **English:** approved.
- **Portuguese:** approved, with service and agent-step names kept in English (gate, guard, route, retrieval,
  verification, answer cache, redaction, the model gateway; the eight steps by their graph node names), as in the
  code. The same rule was applied to `site-code-map-pt.md` and `site-evals-pt.md`.

The last code review (2026-12-09) changed two sentences after André's reading, with his OK: the
Portuguese LangSmith sentence says only the personal data is masked, and the admin sentence drops "never
through the public edge" in both languages to make room (`f9d5c3c`); LangSmith's full trace is "scrubbed the
same way" as the questions, since the redactor doesn't detect names (`ac889fe`).

The review also changed `site-code-map-{en,pt}` (approved by André the same day): the brain data follows a new
corpus without a site build, while the pages come from the zorzo-site build a merged corpus change starts; the
workspace has four apps built into three images (the evals job runs on the API image).

## Size

`get_document` returns whole chunks up to `CONTEXT_MAX_TOKENS` (2,500), counted at the gateway's
`CHARS_PER_TOKEN` (3), so the post must fit for the tool to open it whole (decision on post size, owner's option
(a)). At `ac889fe`, the chunk text (front matter excluded) is about 2,326 tokens in English and 2,494 in Portuguese.
All 10 chunks of each fit. André kept the cap (2026-12-09): it bounds every question's prompt, so a post that has
to grow becomes a series instead.

## Coverage of the five absorbed pairs

Each section of the removed `site-overview`, `site-pipeline`, `site-verification`, `site-defenses` and
`site-privacy` pairs (English sections shown; the Portuguese mirror the same structure), against the post section
that now carries its facts. "Partly" means some facts were dropped by André's call, listed below.

| Removed document · section | Post section |
| --- | --- |
| overview · intro | What the site is (partly) |
| overview · How the code is written | How the code is written (partly) |
| overview · Three parts | What the site is (partly) |
| overview · Stack | Stack and hosting (partly; the front is Astro now) |
| overview · Hosting | Stack and hosting (S3, CloudFront and Caddy superseded by Pages and the Tunnel, ADRs 0018–0021) |
| overview · Built to be adapted | What the site is (partly) |
| pipeline · intro, The gate, The agent's steps, Live steps | The path of a question (partly) |
| pipeline · When things fail | When things fail |
| pipeline · Conversations | The path of a question |
| verification · intro | Claims and the judge |
| verification · Claims and citations, The judge, Rules about a real person, Links and the canary | Claims and the judge (partly) |
| verification · The answer cache | The answer cache, and the retention table |
| defenses · intro, The layers | Defenses and cost (partly) |
| defenses · Cost and abuse | Defenses and cost, and What is stored and for how long |
| defenses · The admin side | Defenses and cost (the admin only through an SSH tunnel; secrets only in the environment) |
| privacy · intro, What is never stored, Retention, Public traces | What is stored and for how long (partly) |
| privacy · Who answers the questions | Who answers the questions (the provider list is the current one) |

**Facts André brought back (2026-12-09):** the admin only through an SSH tunnel; secrets only in the environment,
never in the repository, traces or logs; LangSmith's 14-day retention of the masked full trace; the backup in a
separate R2 bucket, and why the corpus and brain data need none; a trace André can hide from public view; no
accounts and no logins; a stored answer passing the link and canary checks again, and a new corpus or model
version starting with an empty cache. He also had the security review stated as the project's rule (only when
the change touches logs, secrets, configuration, errors or authentication).

**Dropped by André's call (2026-12-09):** running the whole system locally without his accounts (Ollama for the
providers, Turnstile's test keys), which didn't fit the size cap; and internal detail that stays in the public
HLD and LLD: the L0–L6 layer ids, the SSE heartbeat, reciprocal rank fusion, card numbers in the scrubbing, the
answer's optional gap sentence, the law-firm example, UptimeRobot, the deploy over GitHub Actions and SSH (F05
changes it), the Full Cycle course tied to the workflow, his questions to the code, the lint/types/tests list,
and the finer rules about a real person (no opinions he didn't state, nothing negative about a client,
superlatives quoted word for word). Facts the old documents stated that are no longer true (NVIDIA NIM in the
chains, a provider rerank before the local cross-encoder, dashboards "planned") were replaced by the current ones.

## Sources

| Post section | Drafted from |
| --- | --- |
| What the site is | HLD "1. Context and goals", "5. Architecture"; LLD "1. Code structure"; ADR 0021 |
| How the code is written | `AGENTS.md` "Planning", "Git conventions" |
| Stack and hosting | HLD "5. Architecture", "9. Deployment and environments"; LLD "1. Code structure"; ADRs 0018–0021; `infra/compose.yaml` |
| The path of a question | HLD "6.1 Ask a question"; LLD "6.3 Agent run", "6.5 Tools", "6.7 Rate limit"; `config/limits.yaml` |
| Claims and the judge | LLD "6.4 Answer contract and verification" |
| The answer cache | LLD "6.9 Answer cache" |
| Defenses and cost | HLD "8. Cross-cutting concepts", "Security and privacy"; LLD "3. Cross-cutting implementation concepts", "Security", "6.2 Daily budget", "6.7 Rate limit"; `infra/compose.yaml` (`dashboard-admin`) |
| When things fail | HLD "6.2 Degradation"; LLD "6.6 Circuit breaker", "6.8 Free quota" |
| Who answers the questions | `config/models.yaml`; HLD "4. System context" |
| What is stored and for how long | HLD "7. Data"; LLD "6.11 Retention", "7. Background processes"; `config/limits.yaml` |

Every rule value the post states has a row in `tests/ingest/test_corpus_values.py` (F01-T18's rule): the rate
limits, the daily budget, the request deadline, the question length, the candidates and the rerank count, the
session's idle time, one reformulation and one repair, the cache similarity and every retention row. LangSmith's
14 days is the provider's retention, not a value of this system.
