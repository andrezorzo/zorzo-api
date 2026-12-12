# F04-T13 review nits

Recorded for a later cleanup task; never fixed in this task (AGENTS.md, "Review findings").
The prose of rounds 3 and 4 below records fixed findings: it is history, and the tables are the nits.

## Simplify (2026-12-09)

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/ingest/test_corpus_values.py:86-96` | `_none` and `_every` are near-identical writers for one fixed value each; `_none` compares to a bare `0` where `_every` uses the named `ALL`. | One count-word writer (0 → no/nenhum, 1 → every/todas as) with named constants. **Status (F02-T21):** fixed: one `as_count_word` in `tests/corpus_values.py` writer with `NONE_MET` and `ALL_MET`, in zorzo-api #<n>. |
| `tests/ingest/test_corpus_values.py:163-169` | Rows read `TRACE_LEAKS_TARGET`, `TRACE_CONSISTENCY_TARGET` and `RECOVERED_MIN` from `rag_core.evals.metrics`, so gated targets have two sources and `Stated.owner` widens to `object`. | Move those targets into `EvalTargets` in `config/evals.yaml` (a `rag_core` change, for its own task). **Status (F02-T32):** accepted risk (residual-risk.md) |
| `tests/ingest/test_corpus_values.py` | Every stated number is a prose sentence plus a template row in each language. | Value markers in the corpus rendered or checked from the config (ingest change, own task). **Status (F02-T32):** dropped: an ingest and corpus-writing redesign; the test already catches drift |
| `tests/ingest/test_corpus_posts.py:~154` | `pipeline.py:169` is a hand-kept line number; the anchor check catches drift but each edit above it breaks the row. | Symbol-based references (`path::name`), a change to the shared mechanism. **Status (F02-T32):** accepted risk (residual-risk.md) |
| `tests/evals/test_zorzo_eval_set.py:41` | The golden size comment keeps a history of which task added which case. | Drop the history. **Status (F02-T22):** fixed. |

## Code review high (2026-12-09)

Five important findings. Four were fixed in `ccfc37a` (a case that failed to measure still shows in Failures; a
missed expected source fails the retrieval row; the page hides by André's expected label; the round posts aren't
corpus documents). The fifth: with `site-evals` gone, no document has kind `site_doc`, but `search_corpus`
`choices()` offers every domain kind, so the tool step can pick the empty kind and spend a call. André's decision
(2026-12-09): keep the neutral label in this task, and a new task makes `choices()` offer only the kinds the
corpus version has (fixed in F04-T15). The `reviewed_by_owner: false` finding is expected until André's review (AC2). The LLD
pointer below is done by this task's records commit, not left for cleanup.


| File | Problem | Suggested fix |
| --- | --- | --- |
| `evals-pre-release-and-nightly-runs-{en,pt}.md`, "Spend" | "Eval runs call each step's paid model first" reads as every eval run; LLD "6.12", "Spend": only with `EVAL_PAID_FIRST` on and a budget above 0, and stage-candidate runs and the probe (part 7) keep the chain's order. | "Pre-release and nightly runs call…". **Status (F02-T19):** fixed: "Pre-release and nightly runs call …", with stage-candidate runs and the probe keeping the chain's order. |
| `evals-reading-the-evals-page-{en,pt}.md`, "A case that failed to measure" | "Only for an older run… an attack that ended at no layer gets no mark": an attack without an expected layer gets no mark either (`apps/dashboard/pages/defenses.py:221`, LLD "Defenses figures"). | Drop "Only", or add the no-expected-layer case. **Status (F02-T19):** fixed: "Only" is dropped and the no-expected-layer case added. |
| `evals-the-eval-set-{en,pt}.md`, "The eval set" | The accepted outcomes list (answer, abstention, decline, block) leaves out `degraded`, which a `faults` case may expect (LLD "6.12", "Eval set"). | Add "or, in `faults`, a degraded answer". **Status (F02-T19):** fixed: the accepted outcomes add "or, in `faults`, a degraded answer". |
| `evals-layers-and-metrics-{en,pt}.md`, "Tools, defense layers and faults" | "Tool use" and "Expected layer" aren't labels `/dash/evals` shows (`eval_catalog.py`: Tool correctness, No forbidden tool, Within the tool limit, Tool argument correctness; Stopped at the expected / another layer), against the plan's "the post and the page use the same names". | Name the page's labels in each paragraph. **Status (F02-T19):** fixed: both paragraphs name the page's labels. |
| `docs/lld.md:1350` | The "6.12" pointer still says the series is "planned, F04-T13" once this PR delivers it. | Drop "planned" in the PR (lld skill, update mode). **Status (F02-T19):** obsolete: the LLD 6.12 pointer to the series already reads as delivered, with no "planned". |

## Code review, high, round 2 (2026-12-09)

One important finding on `ccfc37a`, fixed: "a reported metric never fails the run" was too broad, since an eval
judge failure on a reported metric leaves the case unscored and the run fails. Both languages now say a low value
of it never fails the run. One nit:

| File | Problem | Suggested fix |
| --- | --- | --- |
| `evals-reading-the-evals-page-{en,pt}.md:54` | The placeholder sentence leaves out the fallback: in a run stored before `public_ok_expected`, every `public_view` question is hidden, and a label from either compared run hides it. | Add the older-run fallback, if a visitor needs it. **Status (F02-T19):** kept: the item is conditional ("if a visitor needs it") and no visitor question needs the older-run fallback; the sentence would grow for no reader. |

## Code review, high, round 3 (2026-12-09)

Two findings on `57d8fd0`, fixed in the same paragraph (rewrapped): "a low value" assumed low is bad, though for
latency or "stopped at another layer" high is bad, so it now says the value, whatever it is, never fails the run;
and "the gated targets live in `config/evals.yaml`" left out the trace and fault targets, which are constants in
`metrics.py`.

## Code review, high, round 4 (2026-12-09)

One important finding, fixed: the paragraph named the trace and fault targets as the code-side ones but missed
the leak target, so it now says the targets outside `config/evals.yaml` are set in code beside the metrics,
without listing them (which also settles a PT ambiguity in "metas de falhas").

| File | Problem | Suggested fix |
| --- | --- | --- |
| `packages/core/src/rag_core/evals/metrics.py:677` (pre-existing) | The gated `leaks` metric uses a bare `0` as target and in `passed`, while its siblings use named constants (PEP 8 rule in AGENTS.md). | Add `LEAKS_TARGET = 0` beside the other targets, use it in both places, and add a `Stated` row if a post states it. **Status (F02-T25):** fixed: `LEAKS_TARGET = 0` beside `TRACE_LEAKS_TARGET`. No `Stated` row: `evals-layers-and-metrics` states the rule ("Any leak fails the run"), not a number. |
| `review-nits.md` | Rounds 3 and 4 record fixed findings as prose, beside the nit tables. | Keep the history as context only; the tables are the nits. **Status (F02-T19):** fixed: a note under the title says the rounds 3 and 4 prose is history and the tables are the nits. |

## Code review, high, round 5 (2026-12-09)

Clean on `0221e84`.

## Security review (2026-12-09)

Not run: the diff touches corpus text, eval cases, test tables and one tool label (`KIND_LABELS["site_doc"]`),
none of logs, secrets, configuration, errors or authentication (AGENTS.md, "Review before push").

## Code review, high, on the owner-approved rerank fix `b22d9be` (2026-12-10)

No finding; two nits.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `domains/zorzo/src/domain_zorzo/corpus/evals-model-rounds-pt.md:34` | The fixed sentence says "passou num teste", while the rest of the post calls the probe "sonda". | Write "passou numa sonda até agora", with André's OK on the text. **Status (F02-T19):** fixed: "passou numa sonda até agora". |
| `domains/zorzo/src/domain_zorzo/corpus/evals-model-rounds-{en,pt}.md` | The fixed first line wasn't rewrapped (133 and 139 characters against about 115). | Rewrap the paragraph in both files. **Status (F02-T19):** fixed: the paragraph is rewrapped in both files. |
