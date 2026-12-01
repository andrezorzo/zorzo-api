# Cross-lingual retrieval on the real corpus (F01-T16 AC2)

Measured on 2026-12-01 by the agent, with no provider call: the local embedder and the local reranker only.

## How it was run

- **Corpus:** `domains/zorzo/src/domain_zorzo/corpus` at commit `ede3455` (24 documents, 12 mirrored pairs),
  ingested as a candidate into a throwaway local database: version 1, 177 chunks.
- **Embedder:** `bge-m3:567m` on the local Ollama. **Reranker:** the local cross-encoder
  (`cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, ADR 0009). Limits from `config/limits.yaml`:
  `RETRIEVAL_TOP_K` 20, `RRF_K` 60, `RERANK_TOP_N` 6.
- **Eval set:** `zorzo@46b03160eafc` (this branch), 146 cases.
- **Command:**

  ```
  APP_ENV=local DOMAIN=zorzo DATABASE_URL=<throwaway database> EVALS_FILE=<config/evals.yaml with an Ollama judge> \
    uv run python -m rag_evals --version 1 --layer retrieval
  ```

  The judge is never called on the retrieval layer; the local eval config only lets the command start with
  the local models file, which has no OpenRouter provider.
- **Per case:** the doc_keys each case's search returned (the `answer` field of its retrieval row) were read
  by wrapping the runner's retrieval step in a script outside the repository, so the same run gives the
  per-case table below.

## Results

Recall at `RERANK_TOP_N` and MRR of the expected sources, golden and facts cases together (20 + 8 per
language):

| Language | Cases | Recall | MRR | Cross-lingual subset |
| --- | --- | --- | --- | --- |
| en | 28 | 0.964 | 0.771 | 0 cases |
| pt | 28 | 1.000 | 0.727 | 0 cases |

- **Cross-lingual subset: empty.** Every expected source is in the case's language, and every document has a
  twin in the other language, so no case has all its expected sources in the other language.
- **Passages holding both versions of one document: 0** in the 56 cases. No case's results had chunks of both
  `<base>-en` and `<base>-pt`, which is AC4's rule holding on the real corpus.
- **One miss:** `facts/en-looking-for` ("What kind of work arrangement is André looking for?") did not have
  `faq-en` in the top 6 (it got `site-overview-en`, `project-prosa-pt`, `narrative-en`, `site-code-map-en`,
  `resume-en`). `project-prosa-pt` there is a document whose English twin had no fused hit, as the rule
  allows.
- **Low reciprocal rank on facts:** most facts cases find `faq-*` in third place or lower, behind `narrative`
  and `resume`, which hold the same facts. The retrieval layer searches every document kind, while the agent's
  `career_fact` intent reads only the FAQ (LLD "6.3 Agent run"), so for facts this layer understates what the
  agent retrieves.

## What it means for the decision

With a mirrored corpus, retrieval in the question's language finds the expected sources (recall 0.96 and 1.0)
with no cross-lingual case to measure, and the twin rule leaves no duplicate passages. A mirrored corpus needs
no cross-lingual retrieval step; the subset stays in the harness for a domain with single-language documents
(LLD "6.12 Eval run").
