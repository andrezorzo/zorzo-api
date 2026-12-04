# 01: Evals page with the current results

**Status:** in progress

**What to build:** An evaluator opens `/dash/evals` and sees the latest pre-release run of the version visitors use now: its date, and each metric per layer and per language with its value, target, pass or fail and `n`, exactly as the run stored them, each with one plain sentence and a link to its definition. The page lists the domain's datasets with what each covers, its number of cases and a link to its file in the public repository, and says real visitor questions enter them only anonymized and after André's review. With no active version it says there are no results yet. In English and Portuguese, like the other public pages (spec "The page").

**Decisions owned:**
- The metric catalog the dashboard holds: each metric's name, layer and plain sentence (spec "Layers", "Plain sentences").
- Which run is the current one and which is the previous version's (spec "Current results", "Flipped results").
- The page's sections and their order, with room for the failures, the trend, the live block and anything else later tasks add.

**Blocked by:** None (can start immediately).

- [ ] **AC1** · The current results are the latest stored `pre_release` run of the active version, shown with its date, corpus version and models version; every value, target, verdict and `n` equals the stored metrics, and a metric with no target shows as reported.
- [ ] **AC2** · Metrics are grouped by layer (retrieval, generation, end to end) and shown per language, each with its plain sentence and a link to its row in LLD "6.12 Eval run".
- [ ] **AC3** · The datasets list shows each dataset with its description, its number of cases (distinct case ids of the current run) and its link, plus the anonymized-and-reviewed sentence.
- [ ] **AC4** · With no active version, or no stored run for it, the page says there are no results yet and still lists the datasets.
- [ ] **AC5** · The page follows `lang` with the fallback to English, links to the other language and sends the pages' cache header.
- [ ] **AC6** · The layout is checked at 390, 820 and 1536 px with a manual script and screenshots in the task folder, with no sideways scroll at 360 px.
- [ ] **AC7** · LLD "Dashboard pages" marks `/dash/evals` as existing for what this task delivers.
