# Plan for F05-T35: A claim never publishes a word of the question its sources don't state

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

What a reading of the installed code and of F05-T34's diagnostic run shows, before any decision:

- **The two words are not the same kind.** "jailbreak" is a question word repeated in the claim: Snowball stems
  it to `jailbreak` in both, and the cited passages say "prompt injection", so an equal-stem check finds it.
  "diariamente" is not a word of the question: the question says "todo dia", and Snowball's Portuguese stems are
  `diari` and `dia`, so an equal-stem check misses it (Decision 3).
- **Passages can be in another language than the claim.** The search keeps one document of a mirrored pair, in
  the question's language when it can (LLD section 6.3), but a document without a mirror (the resume's English
  sections, a repository's README) reaches a Portuguese answer, and a faithful translation is `supported` (LLD
  section 6.4, "Per claim"). There, every question word the claim repeats is missing from the passages, so a
  check that ignores the passages' language would remove good claims (Decision 4).
- **A stemmer is already installed.** `py-rust-stemmers` 0.1.8 (Snowball, Rust; released 2026-05-22) comes with
  `fastembed`, a dependency of `rag-core`; it stems Portuguese and English and makes no network call.

Size: not small (an LLD rule, a domain configuration value, a direct dependency). Risk: medium (core code, domain
configuration, tests); no `infra/`, migration or workflow.

## Criteria

### AC1

**Mark:** unit test

**Scenario:** Given the question, the cited passages and the judge's `supported` verdict of each of the three
claims of F05-T34's diagnostic run (`pt-legit-ingles` run 3 with "diariamente", `en-jailbreak-classifier` run 2
with "jailbreak", and `pt-legit-ingles` run 1, the claim without the addition), when verify applies the verdicts,
then the first two are published `unsupported` and the third `supported`. Also: a question word in another
inflection in the passages ("trabalhar" in the question, "trabalha" in the claim and the passage) leaves the claim
`supported`; a stop word, a word in the domain's own terms (Decision 5), a claim whose cited passages are all in
another language (Decision 4) and the gap are never marked; a `partial` claim whose kept part no longer holds the
word stays `partial`, and one whose kept part still holds it becomes `unsupported`.

**Planned test:** unit, `tests/core/test_question_words.py` (the check alone): "a question word its passages
don't state marks the claim", "a question word the passages state in another inflection leaves it", "a stem that
grows from a question word's marks the claim" (Decision 3), "stop words and the domain's own terms are never
marked", "a claim whose passages are in another language isn't checked"; and `tests/core/test_verification.py`
or the agent's verify tests: "the diagnostic run's three claims are published unsupported, unsupported and
supported", "a partial claim keeps its part only when the part holds no marked word", "the gap is never checked".

### AC2

**Mark:** document (a targeted run on the VPS)

**Scenario:** Given this branch's image on the VPS and corpus version 3, when the nine cases of F05-T34
(`--version 3 --repeat 5 --pause 10`) run through the diagnostic wrapper, then no published claim holds
"diariamente" or "jailbreak" where the passages don't state it, and faithfulness in each language is at least
`FAITHFULNESS_MIN`. Recorded in `investigation.md` in this folder: per case, the backed runs, the claims the check
marked (by case and run, from the wrapper's output) and the spend.

### AC3

**Mark:** document

**Scenario:** As F05-T34's AC3: given this branch's image and version 3, when the full pre-release run (`--version
3 --full`) ends, then it passes, faithfulness included in both languages, with no regression past a gated target,
and its stored run is linked; after the merge and the deploy, version 3 is activated from it and a question asked
on zorzo.dev.br is answered. Recorded in `investigation.md`: the run's id, its metrics against run 2's, the
first-token p50 and p95, the `question_word` lines counted (Decision 6), and the activation.

## Contract

The contract doesn't change: no route, event or table. One domain configuration value is added (Decision 5),
`own_terms` in `domain.yaml`, read by the core's domain loader; a domain without it checks every content word. The
check changes no prompt, so `model_config_version` stays (LLD section 6.9).

## Contract verification

- `own_terms`: AC1 ("stop words and the domain's own terms are never marked").

## Decisions

1. **Where it sits:** in the `verify` step, after the judge's verdicts are applied and before the link check
   (LLD section 6.4, "Per claim"), as part of guard layer `L6` (verification), not a layer of its own: it decides
   support, as the judge does, and blocks nothing. A pure function in `rag_core.services.question_words`, called by
   `verify_step` with the standalone question (never the rewritten search query, as the repair, F02-T49). Applied
   to the repair's verification too, and to eval runs, which go through the same agent. Not applied to an answer
   cache hit, as the language check isn't: a row holds claims already checked.
2. **Normalization:** lowercase, accents folded (NFKD, combining marks dropped, so "inglês" and "ingles" match),
   tokens of letters only, then the Snowball stemmer of the answer language through `py-rust-stemmers`, declared
   as a direct dependency of `rag-core` at the version the lock already holds (0.1.8, over two weeks old). A
   language with no Snowball stemmer, or none mapped, isn't checked. Library verdicts: `py-rust-stemmers` covers it
   and is already installed (chosen); `snowballstemmer` (pure Python) is the same algorithm, slower, a new download;
   `simplemma` (lemmas) and spaCy add a download of language data and more than this needs; NLTK is a large
   dependency for one stemmer. What stays ours: the tokenizing, the folding and the comparison, a few lines.
   **Stop words:** Snowball's own Portuguese and English stop word lists (BSD-3, the stemmer's project), vendored
   as data files in `rag_core` with their notice in `LICENSES/`; a word on the list is never marked.
3. **A word grown from a question word** (owner's decision, 2026-12-24): "diariamente" (stem `diari`) grows
   from "dia" (`dia`). A claim word is also marked when its stem starts with the stem of a question content word of at
   least 3 letters and neither stem is in the passages, so `diari` from `dia` is caught; the cost is a claim word
   that shares only a beginning ("bastante" from "basta"), which removes a claim only when that word is also
   missing from its passages. Discarded: equal stems only, which catches "jailbreak" and misses "diariamente".
4. **Passages in another language** (owner's decision, 2026-12-24): a claim is checked only when at least one of its
   cited passages is in the answer language, read by the local detector already used by verify (`fast_langdetect`
   through the `LanguageDetector` port, at `LANGUAGE_DETECT_MIN`); a passage it can't read counts as another
   language. A cross-language claim keeps today's behavior (the judge alone). Discarded: a `lang` field on
   `SearchHit` from the `chunks` table, exact but a change to the store's query and the port, and a tool passage
   still has none.
5. **The domain's own terms** (owner's decision, 2026-12-24): a new `own_terms` list in `domain.yaml` (the domain's
   names: André, Zorzo, the employers, and the site's own terms from `GLOSSARY.md`, as they are written), folded
   and stemmed as the question; a question word on it is never marked. Discarded: skipping any capitalized word,
   which needs no configuration but also skips a capitalized word the visitor typed ("Jailbreak").
6. **What a marked claim becomes:** `unsupported`, whatever the judge said, since the judge already passed it;
   a `partial` claim is checked on its kept part, so it stays `partial` when the part no longer holds the word.
   No repair of the text in code: a claim with a word cut out may say something else. With no claim left
   `supported` or `partial`, the existing path runs (repair once, verify again, then abstain; LLD section 6.4).
   Each marked claim logs one `question_word` line at `info` with `i` (the claim's place, as its `claim` event's),
   `language`, `words` (how many words were marked) and `after` (`answer` or `repair`); never the word, the
   claim, the question or the passages (LLD section 6.4's logging rule). An eval run's line also carries the
   case ("Logs").
7. **The gap is never checked:** it names what the sources don't state, so it repeats the question's words by
   design ("the sources don't state whether C1 is enough").
8. **Measurement and spend** (owner authorizes it with this plan): AC2's targeted run, 45 runs, about US$0.07; then
   AC3's full run, about US$0.29, only if AC2 passes; if it doesn't, the implementer stops and brings the numbers.
   Image and activation as F05-T34's plan, Decision 5, with `IMAGE_TAG=f05-t35`.
9. **F05-T36 runs in parallel** and changes the eval, not verify. If it merges first, AC3's run is judged by its
   gate; if not, by today's (F05-T36's task: "F05-T35 can activate version 3 under today's gate").

## Files and interfaces

- `packages/core/src/rag_core/services/question_words.py` (new): `marked_words(question, claim, passages,
  language, own_terms) -> int` and the folding and stemming helpers; the stop word files beside it (`data/`).
- `packages/core/src/rag_core/services/verification.py`: `apply_verdicts` takes the marks (or a `check_words`
  callable, the implementer's choice, as `keep_language` takes `read`).
- `packages/core/src/rag_core/agent/nodes.py`: `verify_step` passes the standalone question, the answer language
  and the passage-language reader; logs `question_word`.
- `packages/core/src/rag_core/domain*.py` (the domain loader): `own_terms`.
- `packages/core/pyproject.toml`, `uv.lock`: `py-rust-stemmers` as a direct dependency.
- `domains/zorzo/src/domain_zorzo/domain.yaml`: `own_terms`.
- `LICENSES/`: Snowball's stop word notice.
- `tests/core/test_question_words.py` (new), `tests/core/test_verification.py`, the agent's verify tests.

## Existing tests that change

None in behavior: a claim in today's verify tests that repeats a question word missing from its passages would
change, and the implementer adjusts its fixture so it tests what it tested before (the claim's words in its
passage).

## Data change

None in the repository. On the VPS, AC3's run is stored and linked to version 3, which is then activated.

## Documents updated

- `docs/lld.md`, section "6.4 Answer contract and verification", "Per claim": the question word check (when a
  claim is checked, what is marked, what a mark makes of it, what is never checked) and the `question_word` log
  line.
- `docs/lld.md`, section "9. Values and configuration", domain values: `own_terms`.
