# Plan for F01-T18: Visitor-facing review nits

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The task fixes three review nits from F01-T16 that change what a visitor sees. Instagram contact details stop
being at risk of being cut from a claim. The site's documents can no longer state a rule value that differs from
the configuration. A degraded-mode question gets the mirrored document in its own language.

## Criteria

### AC1

**Mark:** unit test

**Scenario:** Given the zorzo `link_hosts`, when a claim cites the FAQ's contact sentence with the Instagram
handle (`Instagram (@zorzo.dev.br)`), then the link check lets it through, since a handle with no scheme, `www`
or `//` is not a link. A claim that writes the profile URL (`https://www.instagram.com/zorzo.dev.br/`) is held
to the allowlist like any other URL. The reviewer finds in LLD "6.4 Answer contract and verification", item
"Links", that contact links reach the page only through `done.contact`, so `instagram.com` stays out of
`link_hosts`. `domain.yaml`, the link check and the `site-verification` documents agree.

**Planned test:** unit, `tests/core/test_guard.py`, "a contact handle with no link passes the link check".

### AC2

**Mark:** unit test

**Scenario:** Given the zorzo corpus and the configuration files, when the test reads each rule value the site
documents state, in both languages, then each value equals its owner's. A changed owner value fails the test
until the corpus is updated, and the test failure names the document, the language and the config key. The
values and their owners:
- `config/limits.yaml`:
  - rate limits (`rate_ip_burst`, `rate_ip_window`, `rate_ip_daily`, and their session twins);
  - `daily_budget_usd`;
  - `request_deadline`;
  - `max_question_chars`;
  - `retrieval_top_k`;
  - `session_ttl`;
  - `cache_similarity` and `cache_ttl`;
  - `chunk_tokens`;
  - the retention periods (`retention_public_traces`, `retention_questions`, `retention_defense_events`,
    `retention_logs`, `retention_retired_versions`).
- `config/evals.yaml`: the eval targets.

**Planned test:** unit, `tests/ingest/test_corpus_values.py`, "the site documents state the configured rule
values" (parametrized by value and language).

### AC3

**Mark:** e2e test of the API

**Scenario:** Given an active version with a mirrored pair (`faq-en` and `faq-pt`), where `faq-en` has the
better fused hit for the question when no language is given, when a Portuguese question is asked in a degraded
mode, then the `degraded` event's passages hold chunks of `faq-pt` and none of `faq-en`. This holds both as the
first question of a session and as a follow-up. The reviewer finds the rule in LLD "6.3 Agent run", "Mirrored
documents", and LLD "6.9 Answer cache", "In degraded mode".

**Planned test:** e2e of the API, `tests/api/test_cache.py`, "a degraded question keeps the mirrored document in
its own language" (parametrized: first question, follow-up). The `mirrored_database` fixture moves from
`tests/api/test_ask.py` to `tests/conftest.py` so both files use it.

## Contract

The contract does not change: no route, SSE event or table is created, changed or removed.

## Contract verification

Nothing to verify: the contract does not change.

## Decisions

- **Contact links travel only in `done.contact`; `instagram.com` stays out of `link_hosts` (AC1).**
  - The corpus gives Instagram as a handle (`@zorzo.dev.br`), which the link check doesn't read as a link.
  - The profile URL is in no passage, so a claim that wrote it would have nothing to back it.
  - `done.contact` already sends every contact option to the page as a link, and `links_allowed` already
    documents this (`services/guard.py`). The LLD records it.
  - Discarded: adding `instagram.com` to `link_hosts`. It would open the allowlist to every Instagram URL a
    model could write, for a link the page already shows.
- **The corpus keeps its numbers, and a test holds them to their owners (AC2).**
  - Visitors ask for these values, and eval cases expect them (`golden/en-rate-limit`,
    `golden/pt-questions-retention`, `multi_turn/pt-cache-follow-up`). Removing them would turn answered
    questions into abstentions.
  - The test has an explicit table: document, language, the sentence with the value in the place, the config
    key and the unit conversion (seconds to minutes or days, decimal comma in Portuguese).
  - Discarded: rendering the corpus from the config. Documents would no longer be plain reviewed text, and the
    owner reviews what visitors read.
- **Values with no config owner stay out of the check:**
  - the LangSmith retention (14 days, the provider's);
  - the monthly cost goal (HLD "Quality requirements");
  - stack versions (Python 3.13, Postgres 17).

  The residual risk is a number added to the corpus later and left out of the table. It stays an accepted
  heuristic gap: the review of a corpus change looks for it.
- **Degraded mode detects the language of every question once, and both the cache lookup and the search use it
  (AC3).**
  - The local detector (fast-langdetect, already loaded and warmed) runs once in `run_degraded`. A first
    question uses the result for the cache lookup, as now, and every degraded question passes it to the search
    as `lang`.
  - An undeclared language (`es`) matches no document, so the best hit decides, as in the agent.
  - The agent's search-only step after a failed `route` stays with the best hit. The agent context has no
    detector, and adding one for that rare path widens every app's wiring.
  - Discarded: using only the first question's detection. Follow-ups, the common case in a long degraded
    period, would stay language-blind.
- **No library.** The task adds no infrastructure. The detector is the one degraded mode already uses.

## Files and interfaces

- `packages/core/src/rag_core/services/search_only.py`:
  - `run_degraded` detects the language once;
  - `_served_from_cache` takes it instead of detecting;
  - `run_search_only` gains `lang: str | None = None` and passes it to `retrieval.retrieve`.
- `tests/core/test_guard.py`: the AC1 case.
- `tests/ingest/test_corpus_values.py` (new): the AC2 table and test.
- `tests/api/test_cache.py`: the AC3 test.
- `tests/conftest.py`, `tests/api/test_ask.py`: the `mirrored_database` fixture (and its `FAQ_PT` twin) moves
  to `conftest.py`.
- `domains/zorzo/src/domain_zorzo/corpus/`: changes only if the AC2 test finds a value that already differs.

## Existing tests that change

- `tests/api/test_ask.py`: `test_a_mirrored_document_reaches_the_answer_once` uses the moved fixture; its
  assertions don't change.
- Degraded-mode tests in `tests/api/test_cache.py`: their behaviour is unchanged. The fixture corpus has no
  mirrored pair, so passing a language to the search keeps the same hits.

## Data change

None.

## Updated documents

- `docs/lld.md`, "6.3 Agent run", item "Mirrored documents": the question's language now also comes from the
  local detector in a degraded mode. The best hit decides only on the agent's search-only step after a failed
  `route`, or for a language that matches no document.
- `docs/lld.md`, "6.4 Answer contract and verification", item "Links": contact links reach the page only
  through `done.contact`. A contact handle with no link fragment passes, and `link_hosts` holds only hosts a
  passage may cite.
- `docs/lld.md`, "6.9 Answer cache", item "In degraded mode": the language is detected once per degraded
  question; the first question's lookup and every degraded search use it.
- `docs/lld.md`, "Configuration", item "Domain values": a rule value a domain document states is held to its
  config owner by a test, so a changed limit fails the build until the corpus follows.
