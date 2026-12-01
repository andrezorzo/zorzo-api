# Plan for F01-T16: Real eval cases and cross-lingual retrieval

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The task replaces the fixture cases of the zorzo eval set with cases that cite André's real documents, so a
run of the real corpus can pass the activation gate. It also makes retrieval keep one version of a mirrored
document (the real corpus has every document in English and Portuguese, zorzo-api #58), and settles the
cross-lingual question of LLD "12. Open questions" for a mirrored corpus. Visitors see no change until the
real corpus is activated, which stays a separate, owner-run step.

## Criteria

### AC1

**Mark:** integration test

**Scenario:** Given the zorzo domain package and the real corpus ingested as a candidate, when the eval set
loads and the harness checks the expected sources against that version (`--layer retrieval`, which needs no
chat model), then every dataset has the sizes of the F01-T11 plan in each language, every expected `doc_key`
exists in the version, and the run does not stop on a missing expected source. Each case was reviewed by
André (human review of the dataset diff, before the PR).

**Planned test:** integration, `tests/evals/test_zorzo_eval_set.py`, "the zorzo eval set cites only the real
corpus" (ingests `domains/zorzo/src/domain_zorzo/corpus/` with the fake embedder, loads the eval set, and
checks sizes per language and that every expected `doc_key` is a document of the version).

### AC2

**Mark:** document

**Scenario:** Given the real corpus ingested locally with the real embedder (`bge-m3` on Ollama) and the local
reranker, when the owner (or the agent, with no provider call) runs the eval command with `--layer retrieval`,
then `cross-lingual-retrieval.md` in this folder records recall at `RERANK_TOP_N` and MRR per language for the
golden and facts cases, the size of the cross-lingual subset (empty for a mirrored corpus), the command and corpus version used, and the number of passages holding both versions
of one document (expected 0, which shows AC4 on the real corpus).

### AC3

**Mark:** document

**Scenario:** Given the PR, when the reviewer reads LLD "6.12 Eval run", then the cross-lingual decision is
there with the numbers of `cross-lingual-retrieval.md` behind it, and the cross-lingual item of LLD "12. Open
questions" is closed.

### AC4

**Mark:** integration test

**Scenario:** Given a corpus version with a mirrored pair (`faq-en` and `faq-pt`, same content in two
languages) and a document with no twin, when a question in Portuguese is searched with the language `pt`, then
the hits hold chunks of `faq-pt` and none of `faq-en`; when the same question is searched with no language
(search-only, which has no `route`), then the hits hold chunks of only one of the two, the one with the best
fused chunk; and the document with no twin is returned either way. Given a question through `POST
/api/v1/ask` on such a version, the passages of `retrieval` never cite both documents of a pair.

**Planned tests:** integration, `tests/core/test_vector_store.py`, "keeps one version of a mirrored document,
in the question's language" and "with no language, keeps the version with the best chunk"; e2e of the API,
`tests/api/test_ask.py`, "a mirrored document reaches the answer once" (a twin of `faq-en` added to the
test corpus of that test only, so the shared fixture corpus and the tests built on it don't change).

## Contract

The contract does not change: no route, SSE event or table is created, changed or removed. The `VectorStore`
port gains an optional `lang` argument (see "Files and interfaces"); ports are internal, not contract.

## Contract verification

Nothing to verify: the contract does not change.

## Decisions

- **One version per mirrored document, chosen after fusion, inside the hybrid search query.** Among the fused
  hits, the chunks of a pair's documents are kept for one document only: the one in the question's language
  when it has a fused hit, otherwise the one with the best fused hit; a document with no twin is untouched.
  Doing it in the same SQL (a window over the fused rows) keeps one round trip and leaves the reranker the
  full candidate list minus copies. Filtering before the vector and full-text arms would save their `k`
  slots, but needs the question's language in both arms and would drop the twin even when only it matches;
  after fusion is simpler and never loses a match.
- **The question's language comes from where it is already known.** In the agent, `route`'s `language`
  (`state["route"].language`); in the eval retrieval layer, the case's `lang`; on the search-only path, none
  (no `route` ran), so the best chunk decides. No language detection is added.
- **No library.** The rule is a few lines of SQL over rows the query already has; there is no infrastructure
  (client, retry, cache, queue) for a library to cover.
- **Real cases are drafted by Claude and reviewed by André before the PR,** one dataset at a time, from the
  corpus text (each `golden` and `facts` case names the documents that answer it). Expected sources are the
  documents in the case's language, since retrieval prefers them. `facts` cases carry the expected answer as
  written in the corpus. Career facts follow the reviewed corpus wording (for example the Titan Shark details
  stay at stack level).
- **The fixture corpus stays as it is.** `tests/fixtures/corpus` is single-language by design (it keeps a real
  cross-lingual case for the harness tests); the real eval set only applies to the real corpus.
- **Measurements spend nothing.** AC2 uses the local embedder and the local reranker; no generation or
  end-to-end layer runs in this task. A full eval run (generation, judge) is the owner's activation step.
- **AC1–AC3 follow the mirrored corpus (owner's decision, 2026-12-01).** With every document in both languages
  and retrieval keeping the question's language, no golden case can have its expected sources all in the other
  language. The task text changed: AC1 drops "at least 4 cross-lingual", AC2 records the subset's size, and
  AC3's decision is that a mirrored corpus needs no cross-lingual retrieval; the subset stays in the harness
  for domains with single-language documents. Discarded: indexing one language at a time for a measurement
  run, which measures a corpus the site never serves.
- **Pairs by `doc_key` convention (owner's decision, 2026-12-01).** `<base>-<lang>` with `<lang>` the
  document's own language (`faq-en` and `faq-pt` share `faq`), computed in SQL from `doc_key` and `lang`, with
  no schema change; the ingest gate refuses a `doc_key` ending in another declared language than its `lang`,
  so a typo can't pair the wrong files. Discarded: an explicit `pair_key` in the front matter and a
  `documents.pair_key` column (a migration, a contract change and one more field to keep in sync).

## Files and interfaces

- `packages/core/src/rag_core/adapters/pgvector_store.py`: `HYBRID_SEARCH` gains the pair rule after `fused`;
  `PgVectorStore.search(..., lang: str | None = None)`.
- `packages/core/src/rag_core/ports/__init__.py`: `VectorStore.search` gains `lang: str | None = None`, its
  docstring the rule.
- `packages/core/src/rag_core/services/retrieval.py`: `search` and `retrieve` take and pass `lang`.
- `packages/core/src/rag_core/agent/nodes.py`: `retrieve_step` passes `state["route"].language`.
- `packages/core/src/rag_core/evals/runner.py`: the retrieval layer passes the case's `lang`.
- `packages/core/src/rag_core/ingest/` (front matter gate): refuses a `doc_key` ending in `-<lang>` of another
  declared language than the document's.
- `domains/zorzo/src/domain_zorzo/evals/{golden,unanswerable,adversarial,benign_tricky,multi_turn,facts}.yaml`:
  the real cases.
- `tests/evals/test_zorzo_eval_set.py` (new), `tests/core/test_vector_store.py`, `tests/api/test_ask.py`.
- `docs/features/01-grounded-answers/tasks/16-…/cross-lingual-retrieval.md` (new record, AC2).

## Existing tests that change

- Tests that call `VectorStore.search` or fake it (`tests/fakes`, if a fake store implements the port) get the
  new optional argument; behaviour is unchanged for single-language corpora, so no assertion changes.
- `tests/evals/*` that load the zorzo eval set against the fixture corpus: they move to a test domain or to the
  fixture eval cases they need, since the zorzo eval set now cites the real corpus. The harness rules they prove
  (sizes, missing source stops the run, cross-lingual subset from the data) stay proven on fixture data.

## Data change

None. No seed or backfill; the real corpus is ingested as a candidate only locally, for AC2.

## Updated documents

- `docs/lld.md`, "6.3 Agent run": new item "Mirrored documents" (what a pair is, the rule after fusion, where
  the question's language comes from).
- `docs/lld.md`, "Interfaces" (VectorStore `search` row): the optional question language and a pointer to 6.3.
- `docs/lld.md`, "6.1 Corpus version" (the ingest gate): a `doc_key` ending in another declared language than
  the document's is invalid front matter.
- `docs/lld.md`, "6.12 Eval run" and "12. Open questions": changed by the PR (AC3), not in the plan commit,
  since they need AC2's numbers.
