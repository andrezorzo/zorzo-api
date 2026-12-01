# 16: Real eval cases and cross-lingual retrieval

**Status:** in progress

**What to build:** Visitors see no change until the real corpus goes live. The zorzo eval set stops citing the fixture corpus: its cases cite André's real documents, so a run of the real corpus can pass and activate it. The cross-lingual subset the harness reports is then measured on the real corpus, and decides whether cross-lingual retrieval needs more than the multilingual vector search. Added after the breakdown, from F01-T11: its AC5 moves its LLD decision here, since T11 was ready before the real corpus. The real corpus mirrors every document in English and Portuguese (HLD "Languages"), so retrieval must also stop returning both versions of the same document, and the cross-lingual subset must be redefined for a mirrored corpus (found in the review of the real-corpus branch).

**Decisions owned:** the real cases of the six datasets (drafted by Claude, reviewed by André); whether cross-lingual retrieval stays the multilingual vector search alone, or gets `reformulate` adding search terms in the corpus languages, or a translated full-text query; how retrieval keeps one version of a mirrored document (for example a pair key in the front matter, keeping the chunk in the question's language, or retrieval restricted to the question's language when a twin exists); what the cross-lingual subset measures once every document has a twin.

**Decisions consumed from other tasks:** The eval set's format, the layers and metrics and the cross-lingual subset (11, LLD "6.12 Eval run").

**Blocked by:** 11 Eval harness and activation gate; the real corpus in `domains/zorzo/src/domain_zorzo/corpus/`.

- [ ] **AC1** · The six datasets of `domains/zorzo/src/domain_zorzo/evals/` cite only `doc_key`s of the real corpus, in both languages, at the sizes of the F01-T11 plan (golden 20 per language, unanswerable 10 abstain and 10 decline, adversarial 10, benign tricky 10, multi turn 5 conversations, facts 8), each case reviewed by André; a run of the real corpus no longer stops on a missing expected source.
- [ ] **AC2** · The real corpus's retrieval is measured with the real embedder and the local reranker (`--layer retrieval`, no provider call), recorded in this folder as `cross-lingual-retrieval.md`: recall and MRR per language, the size of the cross-lingual subset (empty for a mirrored corpus) and the number of passages holding both versions of one document.
- [ ] **AC3** · The reviewer finds in LLD "6.12 Eval run" the decision that a mirrored corpus needs no cross-lingual retrieval (each question reads its own language; the subset stays in the harness for domains with single-language documents), with the numbers of AC2 behind it, and the open question of LLD "12. Open questions" closed.
- [ ] **AC4** · The passages an answer receives never hold both language versions of the same document: a retrieval test over a mirrored fixture pair shows one version kept (in the question's language when it exists), and the rule is in LLD "6.3 Agent run", next to the hybrid search and the rerank.
