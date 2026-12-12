# 16: Provider names in the footer and privacy page

**Status:** in progress

**What to build:** A visitor who reads the site's footer or asks the agent about privacy learns which companies
receive their question: Groq's and Google AI Studio's free tiers, and OpenRouter's paid model, with its daily
cap, when those run out. Since task 14's chain order the free tiers are Groq's and Google's, and OpenRouter is
the paid fallback only, but the footer still says "the free tiers of OpenRouter and Google", the privacy page
("Who answers the questions") still names Google and OpenRouter, and the site overview ("Answer models") still
lists OpenRouter, Groq, NVIDIA NIM and Google AI Studio as free tiers. The corpus text is a new corpus version,
so this task comes after task 15's full run (owner's decision, 2026-12-07; `docs/lld.md`, "Open questions",
free-tier notice).
The same corpus version fixes a stale code reference: the "Understanding the code" site post cites
`zorzo-site/src/content.config.ts:312` for `corpusPosts`, which now sits further down (F04-T10 review nits;
T32-08, added by task 32's triage, owner's decision, 2026-12-11).

**Decisions owned:**
- The wording of the footer line and of the privacy page and site overview passages, in English and Portuguese.
- Whether a test holds the providers the footer and the corpus name to `config/models.yaml`, so a provider added
  or removed in the models config fails a check instead of leaving stale text (`docs/lld.md`, section 8,
  "Free-tier notice", already requires the change; F01-T18's test holding corpus values to their config owners is
  the precedent).

**Decisions consumed from other tasks:**
- The chain order per stage (14).
- Eval runs call the paid entry first (15). Eval runs send eval-set questions, not visitors' questions, so they
  change no privacy text.
- Which `site_doc` documents "How the site works" absorbs (F04-T09): if it absorbs the site overview, the
  passage is fixed in whichever document carries it.

**Blocked by:** 15 Eval runs off the free quota.

- [ ] **AC1** · The footer (zorzo-site), in English and Portuguese, names Groq's and Google's free tiers and
  OpenRouter's paid model with a daily cap; zorzo-site's privacy e2e test checks the new text.
- [ ] **AC2** · The "How the site works" post (corpus `how-the-site-works-en.md` and `-pt.md`, F04-T09), in its
  passage on who answers the questions, names Groq, Google AI Studio and OpenRouter, says which is free and which
  is paid, and keeps what Google may do with what its free tier receives (ADR 0017), and a test holds those names
  to the providers of `config/models.yaml` (the passage on the answer models went with F04-T09; owner's decision,
  2026-12-12).
- **AC3** (moved to the next task that changes the corpus; owner's decision, 2026-12-12: no paid run for a
  line number) · The corpus change is ingested as a new corpus version, and that version is activated only after a
  pre-release eval run passes, recorded in the task folder in the format of task 15's `eval-run.md`, with its time
  and cost.
- [ ] **AC4** · `docs/lld.md` "Open questions": the free-tier notice item is checked, pointing to this task.
- **AC5** (moved with AC3; `docs/lld.md` "Open questions" keeps it) · The "Understanding the code" site post (corpus `understanding-the-code-site-en.md` and
  `-pt.md`) and its row in `tests/ingest/test_corpus_posts.py` cite the line where `const corpusPosts` sits in
  zorzo-site's `src/content.config.ts`, and `test_corpus_posts` passes with `ZORZO_SITE_DIR` set; the change
  rides AC3's corpus version.
