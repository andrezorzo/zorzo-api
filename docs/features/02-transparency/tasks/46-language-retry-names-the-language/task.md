# 46: Language retry names the language

**Status:** in progress

**What to build:** Nothing a visitor sees changes, except that fewer Portuguese answers come back in English. When
an answer's claims read in another of the domain's languages, the answer stage is asked once more (LLD "6.4 Answer
contract and verification", "Language check"), with one more user line: "Your answer was not in `pt`. Write it
again only in `pt`, with the same JSON." The line names the language by its ISO code only. In the pre-release run
of corpus version 23 (2026-12-12, run 10, `../27-gateway-config-and-agent-nits/eval-run.md`), two Portuguese
questions were answered in English (`benign_tricky/pt-data-not-instructions`, `public_view/pt-legit-ingles`): the
local detector read both as English (0.98 and 0.93), no `language_retry_skipped` was logged, so the retry most
likely ran and came back in English again, and the LLD verifies that second answer whatever its language. That
failed Portuguese language match (0.971 against 1.0) and the run. The run's log can't confirm it: an eval run
stores no trace spans, and the retry logs nothing when it runs, so which answer was in which language is not on
record. Owner's decision, 2026-12-12: a new task, then a new pre-release run.

**Decisions owned:**
- How the retry line names the answer language (the domain's language names in `domain.yaml`, e.g. `portuguese`,
  next to the code, or another source) and its wording.
- What the retry logs, so an eval run's log shows each language retry: at least the step (`answer` or `repair`),
  the answer language, the language the detector read in the first answer and in the second, and whether the
  second was kept; never the question's or the answer's text.
- Whether the second answer, when it still reads in another domain language, is kept as today (the LLD's rule) or
  handled otherwise: a behavior change, so the plan proposes it as an open decision for the owner.

**Decisions consumed from other tasks:**
- The language check and its single retry, for `answer` (F02-T17) and `repair` (F02-T27), within the time that
  leaves the judge `VERIFY_RESERVE`.
- `LANGUAGE_DETECT_MIN` and the local detector (LLD "9. Values and configuration").

**Blocked by:** none.

- [x] **AC1** · The language retry line names the answer language in words a model reads unambiguously, not only by
  its ISO code (test).
- [x] **AC2** · Each language retry logs one line with the step, the answer language, the languages the detector
  read in the first and the second answer and which answer was kept, with no question or answer text (test).
- [x] **AC3** · `docs/lld.md` "Language check" describes the retry line and its log (document).
- [ ] **AC4** · A pre-release run on the next corpus version is recorded with its Portuguese and English language
  match, run with the owner's go-ahead (record).
