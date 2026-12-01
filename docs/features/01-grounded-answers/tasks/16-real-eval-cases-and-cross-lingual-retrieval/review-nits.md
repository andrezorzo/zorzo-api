# Review nits

Nits found while reviewing the real-corpus branch (`feature/f01-real-corpus-draft`), the prerequisite of this
task. None was fixed there; they wait for a cleanup task.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `docs/lld.md` ("Domain package", "Tools", "Client behavior") | The zorzo contact list (LinkedIn, GitHub, email, Instagram) is repeated in three places, though `domain.yaml` owns it; each new option means editing all three. | Keep the list only in `domain.yaml` and point to it ("the domain's `contact` options, in their order"). |
| `docs/lld.md` line 371 | The line grew past the document's wrap width when Instagram was added. | Re-wrap the paragraph. |
| `tests/api/test_ask.py`, `tests/api/test_cache.py`, `tests/api/test_guard.py` | Each test hardcodes the zorzo contact labels, so adding a contact option touches three API tests besides `tests/core/test_intents.py`, which already pins the list. | Compare with the labels loaded from `domain.yaml` (as `test_guard.py` already does for the full list) and drop the literal. |
| `docs/lld.md` 6.12 and section 12 | The cross-lingual subset and its open question assume sources stay in their original language; the HLD now says every document exists in both languages, so the subset would be empty. | Update 6.12 and section 12 through the `lld` skill when this task redefines the subset. |
| `docs/features/01-grounded-answers/prd.md` (acceptance criteria), `spec.md` | Both still list the contact links as LinkedIn, GitHub and email, in that order; `domain.yaml` now sends Instagram as a fourth option. | Point to the domain's `contact` list instead of listing it. |
| `domains/zorzo/src/domain_zorzo/domain.yaml` `link_hosts` | Instagram is a contact option and the corpus mentions it, but `instagram.com` is not an allowed link host, so a claim that writes the URL is sent `unsupported`. | Add `instagram.com` (and the test and `site-verification` text), or confirm contact links only travel in `done.contact`. |
| `corpus/site-defenses-*.md`, `site-verification-*.md`, `site-pipeline-*.md`, `site-privacy-*.md` | The site documents copy rule values that `docs/lld.md` and `config/limits.yaml` own (rate limits, budget, cache threshold and TTL, timeouts, retention); a changed limit leaves the site answering the old value. | Add a check comparing the corpus numbers with `limits.yaml`, or describe the rules without the numbers. |
| `domains/zorzo/src/domain_zorzo/examples.yaml` (`en-distributed`, `pt-distributed`) | "Distributed systems" appears nowhere in the corpus, so the full-text arm finds no key term for a featured question. | Rephrase to corpus terms, or check both with `--layer retrieval` in this task. |
| `packages/core/src/rag_core/evals/` (the report of a `--layer retrieval` run) | Abstention and decline print as `0 (target 0.9) n=10 FAIL` on the retrieval layer, which produces no outcome; the partial run reads as failing metrics it never measured (seen in the AC2 measurement). | Count abstention and decline only over cases the end-to-end layer ran, so a retrieval-only run shows `-` with `n=0`. |
