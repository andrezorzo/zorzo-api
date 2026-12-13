# 47: Verify keeps the answer language

**Status:** in progress

**What to build:** Nothing a visitor sees changes, except that Portuguese answers stop coming back in English. In
the pre-release run of corpus version 24 (2026-12-13, run 11, `../46-language-retry-names-the-language/eval-run.md`),
three Portuguese questions were answered in English and the language retry (F02-T46) never ran: the answer's claims
passed the language check, and the text changed after it. The only step that changes a claim's text after the check
is `verify`: a `partial` verdict publishes the judge's `supported_text` in place of the claim (LLD "6.4 Answer
contract and verification"), and the judge, reading English passages, writes it in English. Run 10's two English
answers most likely came the same way.

Each full pre-release run costs about US$0.23 and 1 h 20 min, and a language failure is one case in 65 that a model
gets wrong some of the time. So this task also adds a targeted eval run: only the named cases, each run a number of
times, stored nowhere, so a fix is checked on the failing cases for a few cents before the full run.

**Decisions owned:**
- How the judge is asked to keep the claim's language in `supported_text` (the judge prompt's wording).
- What verify publishes when a partial claim's `supported_text` still reads in another of the domain's languages
  than the answer's: the claim's own text, with which verdict, or another rule. A behavior change, so the plan
  proposes it as an open decision for the owner.
- What that check logs: codes and fixed words only, never the claim's or the question's text.
- The targeted run's command line (for example `--case <dataset>/<id>`, repeatable, and `--repeat N`), what it
  reports per case, and that it stores nothing and never counts as a pre-release run.

**Decisions consumed from other tasks:**
- The language check, its retry and its log (F02-T17, F02-T27, F02-T46).
- `LANGUAGE_DETECT_MIN` and the local detector (LLD "9. Values and configuration").
- The eval command's options and what a run stores (LLD "6.12 Eval run").

**Blocked by:** F02-T46.

- [x] **AC1** · The verify judge's prompt asks for the supported part in the claim's own language (test).
- [x] **AC2** · A `partial` claim whose `supported_text` reads in another of the domain's languages than the
  answer's is not published in that language (test).
- [x] **AC3** · Each time that check fires it logs one line, with no claim, gap or question text (test).
- [x] **AC4** · The eval command runs only the named cases, each the given number of times, stores nothing and
  reports each case's language match (test).
- [x] **AC5** · `docs/lld.md` describes the check, its log and the targeted run (document).
- [ ] **AC6** · A targeted run of the four Portuguese cases answered in English in runs 10 and 11 (five answers),
  five times each, has every answer in Portuguese; then a pre-release run on the next corpus version is recorded,
  both with the owner's go-ahead (record).
