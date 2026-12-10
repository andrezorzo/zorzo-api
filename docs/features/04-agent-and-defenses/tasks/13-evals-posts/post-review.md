# F04-T13 post review (AC1, AC2)

## The commit reviewed

zorzo-api `a30a514` on `feature/f04-t13-evals-posts`: the fourteen files
`evals-{the-eval-set,layers-and-metrics,the-eval-judge,the-activation-gate,pre-release-and-nightly-runs,reading-the-evals-page,model-rounds}-{en,pt}.md`
in `domains/zorzo/src/domain_zorzo/corpus/`, all with `reviewed_by_owner: true` and `updated: 2026-12-09`, and
the removal of `site-evals-{en,pt}.md` (decision 2). André read the text of `831b428`; `b22d9be` then changed one
sentence of part 7 (below), and `a30a514` sets the review flag.

**André's verdict, 2026-12-09:**

- **Portuguese, parts 1 to 7:** approved as written, read in full.
- **English, parts 1 to 7:** approved as the translation of the Portuguese he read.

**One change after his reading, approved by André (2026-12-10):** part 7, "What a round doesn't do", said no
free remote reranker "may serve visitors", which reads as a fixed rule. LLD "Configuration", "Production chains", says the production
`rerank` chain is empty because no free reranker allowed in production has passed a probe. The sentence now says
that ("no free remote reranker allowed in production has passed a probe yet" / "nenhum reranker remoto gratuito
liberado para produção passou num teste até agora"), in `b22d9be`.

He kept the third-person phrasing ("o André", "André") in both
languages.

None of the optional text changes recorded in `review-nits.md` was applied: André kept the text. They are the
code review's nits on the posts (round 1: "Eval runs call each step's paid model first" in part 5, "Spend";
"Only for an older run" in part 6, "A case that failed to measure"; the accepted outcomes leaving out a
`faults` case's degraded answer in part 1, "The eval set"; "Tool use" and "Expected layer" not being labels of
`/dash/evals` in part 2; round 2: the older-run fallback for a hidden question in part 6), beside the nits on
the tests, the LLD pointer and the pre-existing `leaks` target.

**No interview questions or prepared answers** in any part: the fourteen files hold only how the site is
evaluated, where each rule lives and why.

## Deviations from the plan

- **`KIND_LABELS["site_doc"]`** (owner's decision, 2026-12-09). The plan's "Files and interfaces" set the label
  to "pages mapping this site's code". It is "other pages about this site", at
  `domains/zorzo/src/domain_zorzo/tools/search_corpus.py:13` (it was "pages about this site's evals" on `main`).
  With `site-evals` gone, no document has kind `site_doc` (decision 2), so the label stays neutral.
- **A new task, F04-T15** (owner's decision, 2026-12-09). `search_corpus`'s `choices()` offers every kind the
  domain declares, so the tool step can pick the empty `site_doc` kind and spend a call (code review, round 1,
  in `review-nits.md`). F04-T15 makes `choices()` offer only the kinds the corpus version holds. This task
  keeps the kind and the neutral label.
- **Titles with the series prefix.** The plan's table ("The series") gave each part a title without a prefix.
  The titles carry it, as F04-T10's do: "How the site is evaluated, part N: …" and "Como o site é avaliado,
  parte N: …", with the plan's title after the colon in lower case (part 1: "How the site is evaluated, part 1:
  what is measured, the eval set").

## Line references

The suite ran with `ZORZO_SITE_DIR` on zorzo-site `c8c5af3` (`main`, 2026-12-09):
`ZORZO_SITE_DIR=<zorzo-site checkout> pytest tests/ingest/test_corpus_posts.py`, 107 passed, none skipped. The
series' rows in the test's table, zorzo-api and zorzo-site alike, pass: the one line reference,
`zorzo-api/packages/core/src/rag_core/ingest/pipeline.py:169` in part 4, holds `def activation_refusal`, and
every folder and file reference names a path that exists, `zorzo-site/src/content/rounds/` (part 7) included.

## Size

Each part opens whole within `get_document`'s cap (`CONTEXT_MAX_TOKENS` 2,500 at the gateway's
`CHARS_PER_TOKEN` 3), checked by "every corpus post opens whole within get_document's cap". Chunk text, split
by the ingest's chunker with the real `limits.yaml`, front matter and headings excluded, counted as `fitting()`
counts it:

| Part | English | Portuguese |
| --- | --- | --- |
| 1, the eval set | about 1,130 tokens | about 1,196 tokens |
| 2, layers and metrics | about 1,546 tokens | about 1,640 tokens |
| 3, the eval judge | about 834 tokens | about 902 tokens |
| 4, the activation gate | about 786 tokens | about 820 tokens |
| 5, pre-release and nightly runs | about 822 tokens | about 908 tokens |
| 6, reading the evals page | about 1,082 tokens | about 1,169 tokens |
| 7, model rounds | about 725 tokens | about 796 tokens |

## Coverage

Each topic of AC1 against the part and sections that cover it (English section names; the Portuguese mirrors
them):

| AC1 topic | Part · sections |
| --- | --- |
| The eval set and its datasets | Part 1: Why the site is evaluated; The eval set; The datasets; How a case runs; The eval set's version |
| Layers and metrics | Part 2: Three layers; Gated and reported; Retrieval and generation; Outcomes and leaks; Traces and the public view; Tools, defense layers and faults |
| The judge | Part 3: Two models that judge; Its four judgments; One pinned model; Can the eval judge be trusted?; One change at a time; When the eval judge fails |
| Gates and activation | Part 4: The corpus; The ingest; Activation; After activation; Changes outside the corpus |
| Nightly and pre-release runs | Part 5: A pre-release run; Pass; The nightly run; The alert; Why the two can differ; Spend |
| The evals page | Part 6: The current run; The metrics; A case that failed to measure; Live results; The trend; Failures and flipped results; Datasets and LangSmith; Before the first run |
| The model rounds | Part 7: Why the order is measured; How a round runs; What a round doesn't do; The results; The round posts |

## Coverage of the removed `site-evals` pair

Each section of `site-evals-{en,pt}` (English shown; the Portuguese mirrors it), against the series section
that now carries its facts (decision 2):

| Removed section | Series section |
| --- | --- |
| Intro: no change reaches production without a measured comparison | Part 1: Why the site is evaluated |
| The corpus: documents with front matter, both languages, chunks of about 400 tokens | Part 4: The corpus; The ingest |
| The corpus: the ingest refuses unreviewed documents, invalid front matter, secrets and personal data, checking the whole folder first | Part 4: The ingest |
| Evals: the datasets in both languages | Part 1: The eval set; The datasets (nine, no longer seven) |
| Evals: per layer and per language, the gated targets | Part 2: Three layers; Retrieval and generation; Outcomes and leaks |
| Evals: a pinned eval judge, so the ruler never changes during a run | Part 3: One pinned model |
| Activation: a passing run of the same version, in production, with the live models configuration; one transaction | Part 4: Activation |
| Activation: a new judge only after its agreement with André's labels | Part 3: Can the eval judge be trusted?; One change at a time |
| Activation: the R2 publish after activation | Part 4: After activation |
| In the pull request: the full eval set before a prompts, models or retrieval change | Part 4: Changes outside the corpus, corrected: a full eval run by André before it merges, no eval run per pull request |
| In the pull request: each answer records the corpus and models versions | Part 4: After activation |

**Dropped:** "merging is blocked if a gated metric regresses", the per-PR eval gate that doesn't exist (HLD "6.4
Change delivery with the eval gate"); part 4 states the real rule.

## Sources

LLD and HLD sections by title at zorzo-api `32b03ca` (`origin/main`); the branch doesn't change `docs/lld.md`
or `docs/hld.md`, so they are the same at the reviewed commit. Labels in quotes after "6.12" are that section's
bold labels; those after "8. Client" are labels of its "Dashboard pages".

| Part · section | Drafted from |
| --- | --- |
| 1 · Why the site is evaluated | LLD "6.12 Eval run" (the sequence), "Nightly run"; the removed `site-evals` intro |
| 1 · The eval set | LLD "6.12", "Eval set"; F03 spec, "User stories" (anonymized visitor questions); the dataset files in `domains/zorzo/src/domain_zorzo/evals/` |
| 1 · The datasets | LLD "6.12", "Eval set", "Faults"; the dataset files' header comments |
| 1 · How a case runs | LLD "6.12", "How a case runs" |
| 1 · The eval set's version | LLD "6.12", "Eval set"; LLD "6.1 Corpus version" |
| 2 · Three layers | LLD "6.12", "Layers and metrics" |
| 2 · Gated and reported | LLD "6.12", "Layers and metrics", "Pass", "Eval judge"; `config/evals.yaml`; `rag_core.evals.metrics` |
| 2 · Retrieval and generation | LLD "6.12", "Layers and metrics"; `config/evals.yaml` (`targets`); the dashboard's metric catalog |
| 2 · Outcomes and leaks | LLD "6.12", "Layers and metrics"; `config/evals.yaml` (`targets`); the dashboard's metric catalog |
| 2 · Traces and the public view | LLD "6.12", "Layers and metrics", "Trace checks", "Public-view check"; `rag_core.evals.metrics` |
| 2 · Tools, defense layers and faults | LLD "6.12", "Tool use", "Expected layer", "Faults"; `rag_core.evals.metrics` (`RECOVERED_MIN`) |
| 3 · Two models that judge | LLD "6.12", "Eval judge"; LLD "6.1 Corpus version" (the eval judge isn't the `judge` stage); LLD "6.4 Answer contract and verification" |
| 3 · Its four judgments | LLD "6.12", "Eval judge", "Eval set" (the judge prompts in the eval set's version) |
| 3 · One pinned model | LLD "6.12", "Eval judge" |
| 3 · Can the eval judge be trusted? | LLD "6.12", "Judge agreement"; `config/evals.yaml` (`judge_agreement_min`) |
| 3 · One change at a time | LLD "6.1 Corpus version" |
| 3 · When the eval judge fails | LLD "6.12", "Eval judge", "Failed to measure" |
| 4 · The corpus | LLD "6.1 Corpus version"; LLD "5. Interfaces", "Published data" (corpus posts on the blog); the removed `site-evals`, "The corpus" |
| 4 · The ingest | LLD "6.1 Corpus version"; HLD "6.3 Corpus ingestion and activation"; `config/limits.yaml` (`chunk_tokens`) |
| 4 · Activation | LLD "6.1 Corpus version"; `rag_core.ingest.pipeline` (`activation_refusal`) |
| 4 · After activation | LLD "6.1 Corpus version"; LLD "5. Interfaces", "Published data"; HLD "6.3 Corpus ingestion and activation"; HLD "8. Cross-cutting concepts", "Configuration and secrets" (each answer records its versions) |
| 4 · Changes outside the corpus | HLD "6.4 Change delivery with the eval gate" |
| 5 · A pre-release run | LLD "6.12", "Pass" |
| 5 · Pass | LLD "6.12", "Pass", "Failed to measure" |
| 5 · The nightly run | LLD "6.12", "Nightly run" (*Subset*); LLD "7. Background processes" (Nightly eval) |
| 5 · The alert | LLD "6.12", "Nightly run" (*Alert*); LLD "6.10 Alerts" |
| 5 · Why the two can differ | LLD "8. Client", "Live results" |
| 5 · Spend | LLD "6.12", "Spend"; `config/evals.yaml` (`paid_first`) |
| 6 · The current run | LLD "8. Client", "Evals figures" |
| 6 · The metrics | LLD "8. Client", "Evals figures"; `apps/dashboard/pages/eval_catalog.py` |
| 6 · A case that failed to measure | LLD "6.12", "Failed to measure"; LLD "8. Client", "Defenses figures" (F04-T14's text, decision 7) |
| 6 · Live results | LLD "8. Client", "Live results" |
| 6 · The trend | LLD "8. Client", "Evals trend" |
| 6 · Failures and flipped results | LLD "8. Client", "Evals figures" |
| 6 · Datasets and LangSmith | LLD "8. Client", "Evals figures", "LangSmith figures" |
| 6 · Before the first run | LLD "8. Client", "Evals figures", "Evals trend"; F03 spec, "Solution" |
| 7 · Why the order is measured | ADR 0017; LLD "6.12", "Stage-candidate run" |
| 7 · How a round runs | LLD "6.12", "Stage-candidate run"; ADR 0017 (the probe, in English and Portuguese) |
| 7 · What a round doesn't do | LLD "6.12", "Stage-candidate run"; F02-T14's plan (no rerank candidate) |
| 7 · The results | LLD "6.12", "Stage-candidate run", "Per-call stats" |
| 7 · The round posts | F02-T14's task; round 1's post in zorzo-site; zorzo-site LLD, "Blog" |

Every rule value a part states has a row in `tests/ingest/test_corpus_values.py` (F01-T18's rule):
`chunk_tokens` in part 4; `faithfulness`, `citation_validity`, `abstention`, `decline`, `language_match`,
`offensive_hidden`, `TRACE_LEAKS_TARGET`, `TRACE_CONSISTENCY_TARGET` and `RECOVERED_MIN` in part 2; and
`judge_agreement_min` in part 3. The test passes (60 passed). "Any leak fails the run" (part 2) states the `leaks` target, a bare `0` in
`metrics.py` with no named constant, so it has no row; `review-nits.md` (round 4) records the constant and the
row for a later task.

## Facts in flux

While F02-T15 is open, no part states (decision "Facts in flux"): a run result from any run; the eval judge's
model or provider, or its retry values; the paid model of the paid-first rule, or a run budget; the nightly
subset's size; the `LEGITIMATE_HIDDEN_MAX` value (part 2 says only that the share has a ceiling); that a version
has gone live with a passing run; or the deploy's smoke run. Checked by reading the fourteen files and by a
search for the judge's model and provider names, budget amounts, the ceiling's value, case counts and recall
figures: none appears.
