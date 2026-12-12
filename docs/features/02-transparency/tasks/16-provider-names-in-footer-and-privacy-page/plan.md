# Plan for F02-T16: Provider names in the footer and privacy page

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

## Where things stand

- **The footer is stale.** zorzo-site's `src/i18n/en.json` and `pt.json`, `footer.privacy`, still say "the free
  tiers of OpenRouter and Google", and `tests/e2e/privacy.spec.ts` checks that text.
- **The "How the site works" post is already right.** F04-T09 absorbed the privacy page and the site overview
  into it, and its "Who answers the questions" section (`how-the-site-works-en.md` line 99, `-pt.md` the same
  section) already names Groq's and Google AI Studio's free tiers, OpenRouter as the paid fallback and what
  Google may do with what its free tier receives (ADR 0017). The post has no passage that lists the answer
  models: it speaks of "a chain of models" per stage ("When things fail").
- **The stale code reference** (AC5) is real: `const corpusPosts` sits at line 338 of zorzo-site's
  `src/content.config.ts`, and both "Understanding the code" posts and `tests/ingest/test_corpus_posts.py` cite
  line 312.

## Criteria

### AC1

**Mark:** Playwright test

**Scenario:** Given the home page in English and in Portuguese, when the visitor reads the footer, then it names
Groq's and Google AI Studio's free tiers and OpenRouter's paid model with a daily cap, in the wording of
"Decisions"; the old "free tiers of OpenRouter and Google" is gone.

**Planned test:** zorzo-site, `tests/e2e/privacy.spec.ts`, "the free-tier notice shows under the box and names
the providers in the footer" (its footer assertions change to the new text).

### AC2

**Mark:** unit test

**Scenario:** Given `config/models.yaml`, when the test reads its providers, then the "How the site works" post,
EN and PT, in "Who answers the questions", names each one by its public name (Groq, Google AI Studio,
OpenRouter), says OpenRouter is the paid one, and keeps the sentence on what Google may do with what its free
tier receives; a provider added to or removed from the models config without its name in the post fails the
test. With `ZORZO_SITE_DIR` set, the same check reads zorzo-site's footer strings (EN and PT).

**Planned test:** `tests/ingest/test_corpus_values.py`, "the site post and the footer name every provider of the
models config", with a provider-to-public-name map in the test.

### AC3

Moved to the next task that changes the corpus (see "Decisions").

### AC4

**Mark:** document

**Scenario:** Given `docs/lld.md` "Open questions", the reviewer finds the free-tier notice item checked, pointing
to F02-T16.

### AC5

Moved with AC3 (see "Decisions").

## Contract

The contract doesn't change.

## Contract verification

None.

## Decisions

- **Footer wording (approved by the owner with the plan, 2026-12-12).**
  - EN: "Answers use the free tiers of Groq and Google AI Studio and, when those run out, a paid model on
    OpenRouter, with a daily cap. Questions and the passages sent with them may be used by these providers to
    train their models."
  - PT: "As respostas usam os free tiers do Groq e do Google AI Studio e, quando eles acabam, um modelo pago no
    OpenRouter, com teto diário. Perguntas e trechos enviados podem ser usados por eles para treinar modelos."
  - The note under the box ("Mostly free AI tiers…") names no provider and stays.
- **A test holds the names to the models config** (the task's owned decision): yes. `docs/lld.md` section 8,
  "Free-tier notice", already says a provider added or removed changes the footer and the post; F01-T18's
  `test_corpus_values` is the precedent for holding corpus text to its config owner. The provider-to-name map
  lives in the test: a new provider fails it until the map and the texts name it.
- **Two repos, two PRs.** The footer and its e2e test are a zorzo-site PR; the test, the corpus line fix and the
  records are the zorzo-api PR.
- **Library before own code:** nothing to build.
- **No corpus change: AC3 and AC5 move (owner's decision, 2026-12-12, option A).** With the post already right,
  the only corpus change would be AC5's line number, and AC3 makes any corpus change a new version activated only
  after a passing pre-release run (about US$0.22). AC3 and AC5 move to the next task that changes the corpus;
  `docs/lld.md` "Open questions" keeps the stale reference so that task picks it up. Discarded: keeping them,
  which needs a paid run for a line number.
- **AC2's text (owner's decision, 2026-12-12).** Its clause on "its passage on the answer models" described a
  passage F04-T09 removed; it now says a test holds the post's provider names to `config/models.yaml`.

## Files and interfaces

- zorzo-site `src/i18n/en.json`, `src/i18n/pt.json`: `footer.privacy`.
- zorzo-site `tests/e2e/privacy.spec.ts`: the footer assertions.
- `tests/ingest/test_corpus_values.py`: the new provider-name test (the footer part reads `ZORZO_SITE_DIR`, as
  `test_corpus_posts` does).
- `docs/lld.md`, "Open questions": the item checked (AC4), in the task's PR.

## Existing tests that change

zorzo-site's `privacy.spec.ts`: its footer text changes (AC1).

## Data change

None: no corpus change.

## Documents updated

- `docs/lld.md`, "Open questions": a new item, the stale `content.config.ts:312` reference in the "Understanding
  the code" posts and `test_corpus_posts`, to fix in the next corpus version (F02-T16's AC3 and AC5, moved).
- Section 8 "Free-tier notice" already states the rule this task delivers; AC4's checkbox is flipped in the
  task's PR, when the footer is fixed.
