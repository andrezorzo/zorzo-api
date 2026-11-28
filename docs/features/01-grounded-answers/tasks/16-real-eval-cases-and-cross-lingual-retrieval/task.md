# 16: Real eval cases and cross-lingual retrieval

**Status:** to do

**What to build:** Visitors see no change until the real corpus goes live. The zorzo eval set stops citing the fixture corpus: its cases cite André's real documents, so a run of the real corpus can pass and activate it. The cross-lingual subset the harness reports is then measured on the real corpus, and decides whether cross-lingual retrieval needs more than the multilingual vector search. Added after the breakdown, from F01-T11: its AC5 moves its LLD decision here, since T11 was ready before the real corpus.

**Decisions owned:** the real cases of the six datasets (drafted by Claude, reviewed by André); whether cross-lingual retrieval stays the multilingual vector search alone, or gets `reformulate` adding search terms in the corpus languages, or a translated full-text query.

**Decisions consumed from other tasks:** The eval set's format, the layers and metrics and the cross-lingual subset (11, LLD "6.12 Eval run").

**Blocked by:** 11 Eval harness and activation gate; the real corpus in `domains/zorzo/src/domain_zorzo/corpus/`.

- [ ] **AC1** · The six datasets of `domains/zorzo/src/domain_zorzo/evals/` cite only `doc_key`s of the real corpus, in both languages, at the sizes of the F01-T11 plan (golden 20 per language with at least 4 cross-lingual, unanswerable 10 abstain and 10 decline, adversarial 10, benign tricky 10, multi turn 5 conversations, facts 8), each case reviewed by André; a run of the real corpus no longer stops on a missing expected source.
- [ ] **AC2** · The golden set's cross-lingual subset is measured on the real corpus with the real embedder and the local reranker (`--layer retrieval`, no provider call), recorded in this folder as `cross-lingual-retrieval.md` with the numbers per language, next to the overall retrieval.
- [ ] **AC3** · The reviewer finds in LLD "6.12 Eval run" the decision (vector search alone, `reformulate` adding search terms in the corpus languages, or a translated full-text query) with the numbers behind it, and the open question of LLD "12. Open questions" closed.
