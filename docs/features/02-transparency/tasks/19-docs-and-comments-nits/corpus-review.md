# Corpus review (F02-T19, AC3)

For André's text review of the corpus diff (`git diff origin/main...HEAD -- domains/`). Every file edited has
`updated: 2026-12-10`, both languages are edited together and `reviewed_by_owner` stays `true`. No sentence that
`tests/ingest/test_corpus_values.py` or `tests/dashboard/test_post_values.py` reads changed. The retrieval run is in
`eval-run.md`.

## What changed

| Series | Files | Edits (review-nits item) |
| --- | --- | --- |
| How the site works | `how-the-site-works-{en,pt}` | "scrubbed like the questions" is "redacted like the questions" for LangSmith's trace, and traces are "redacted" in both places (L94, L95); lines rewrapped (L76) |
| Understanding the code | `understanding-the-code-{request,backend,site}-{en,pt}` | Gate runs "before anything is embedded" (F04-T10 L28); tests read a copy of the stream schema that the recorder refreshes (L29); the core contract sentence names the API, ingest and evals apps (L30); DeepEval alone for the per-passage reason (L31); "A única tipografia" (L38); the `docs/` sentence keeps only the location and points to the series (L39); site and backend paragraphs rewrapped (L40); typeface sentence moved (L41); page files are thin entries, bodies in `src/components/` (L42) |
| How this was built | `how-this-was-built-{idea-to-spec,code-to-merge,tasks-and-plans}-{en,pt}` | Heading "Building: the implement skill" / "Construindo: a skill implement", which no zorzo-site figure names (F04-T11 L11); `tdd` only when the plan has test-marked criteria (L22); the escalation and the roadmap flip added to `implement` (L23); ADRs offered only when a decision passes the three tests (L24); the CI clause dropped (L25); rewrap (L34) |
| Dashboard posts | `dashboard-*`, `reading-the-dashboard` | Unreadable models file (F04-T12 L22); status written at once on a cooldown change and regularly (L23); Overview row names chunks and documents (L24); sentence on non-chunk tool sources (L25); "in the HTML, and each chart also has a table" (L26); refusals listed as examples (L35); "only a tool returned" (L36); "an earlier entry" (L37); "a row for a block" (L38) |
| Evals posts | `evals-*` | "Pre-release and nightly runs call the paid model first" (F04-T13 L28); older-run mark and the no-expected-layer case (L29); `faults` may accept a degraded answer (L30); the page's metric labels (L31); "passou numa sonda até agora" (L77, **drafted**); rewrap (L78) |

## Items kept (waiting)

- F04-T11 L21 ("Most steps are run by a skill"): the changed sentence moved `pt-distributed` out of the top six of
  the retrieval run (its expected `faq-pt` chunk sits at the sixth slot, so recall fell from 1.0 to 0); it waits for the
  next corpus task.
- F04-T09 L86 ("never through the public edge") and L96 ("card numbers"): `how-the-site-works-pt` is at the size
  test's cap, so both clauses make `get_document` keep 9 of its 10 chunks. Adding them needs a trim of André's
  choosing, in both languages.
- F04-T12 L13 (define the 7 and 30 day windows once): the defenses post states them in a sentence a value test
  reads, so moving it would change a test's expected value. Waits for your call.
- F04-T13 L42 (older-run fallback of the public-view placeholder): conditional ("if a visitor needs it"); not added.
- F02-T17 L13 (a `tools` case worded as a summary in `faults.yaml`): a new case changes the eval-set version, so it
  waits for the next corpus task.

## Your OK

The one **drafted** item (F04-T13 L77, "passou numa sonda até agora") needs your approval or decline; a declined
one becomes "kept" in its `review-nits.md`. The two kept items above can be taken up with a trim you choose.

André's OK on the corpus diff: _pending_.
