# F02-T53 retrieval check

The local retrieval-layer check of the corpus change (plan, AC3), run on 2026-12-19 with the real embedder (Ollama
`bge-m3`) and no version activated:

- **Base, version 37:** the corpus of the commit before the posts changed (`e928154a~1`), extracted with `git archive`
  and ingested with `--source`: 48 documents, 353 chunks (8 embedded, 345 copied). `origin/main` (`112a63b0`,
  #323) differs from it only by a two-line change in the two `understanding-the-code-site` posts, which this branch
  doesn't have; the parent commit was used so that only this task's change differs.
- **Branch, version 38:** this branch at `4bbb671b` (corpus as of `e928154a`): 48 documents, 356 chunks (17
  embedded, 339 copied).

Both versions were evaluated by the branch's code and eval set (`zorzo@3c70d7ba5f0a`), so only the corpus differs.
Method as in F05-T21's and F03-T07's `eval-run.md` (local database, a copy of `config/evals.yaml` with the judge on
Ollama `qwen3:1.7b`, unpaid, timeout 15, budgets 0).

Ingest: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> uv run python -m rag_ingest [--source <extract of the base's corpus>]`.
Eval, under `env -i` with no API key: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database>
MODELS_FILE=config/models.local.yaml EVALS_FILE=<the copy> uv run python -m rag_evals --version <37|38> --dataset
<golden|facts> --layer retrieval`; then, per case, `--case <dataset>/<id> --layer retrieval` for the six dashboard
golden cases and the eight Portuguese facts cases (facts recall was equal, but pt MRR moved). **Cost:** none
(`spent_usd` 0.0 in every report, the per-case runs included).

## Results

| Dataset | Language | Recall base (37) | Recall branch (38) | MRR base (37) | MRR branch (38) | n |
| --- | --- | --- | --- | --- | --- | --- |
| golden | en | 1.0 | 1.0 | 0.851 | 0.848 | 30 |
| golden | pt | 1.0 | 1.0 | 0.776 | 0.756 | 30 |
| facts | en | 0.875 | 0.875 | 0.438 | 0.438 | 8 |
| facts | pt | 0.875 | 0.875 | 0.625 | 0.583 | 8 |

Largest MRR drop: facts pt, 0.042 (limit 0.05).

### The six dashboard cases (recall / MRR)

| Case | Base (37) | Branch (38) |
| --- | --- | --- |
| golden/en-dashboard-budget | 1.0 / 1.0 | 1.0 / 1.0 |
| golden/en-dashboard-trace | 1.0 / 0.333 | 1.0 / 0.333 |
| golden/en-dashboard-pages | 1.0 / 1.0 | 1.0 / 1.0 |
| golden/pt-dashboard-budget | 1.0 / 1.0 | 1.0 / 1.0 |
| golden/pt-dashboard-trace | 1.0 / 0.5 | 1.0 / 0.333 |
| golden/pt-dashboard-pages | 1.0 / 1.0 | 1.0 / 1.0 |

### Facts pt, case by case (recall / MRR)

| Case | Base (37) | Branch (38) |
| --- | --- | --- |
| years-experience | 1.0 / 1.0 | 1.0 / 1.0 |
| remote-since | 1.0 / 0.333 | 1.0 / 0.333 |
| location-timezone | 1.0 / 0.333 | 1.0 / 0.5 |
| contract-type | 1.0 / 1.0 | 1.0 / 1.0 |
| looking-for | 0.0 / 0.0 | 0.0 / 0.0 |
| first-job | 1.0 / 1.0 | 1.0 / 0.5 |
| aleo-period | 1.0 / 0.333 | 1.0 / 0.333 |
| study-dates | 1.0 / 1.0 | 1.0 / 1.0 |

- **Golden:** recall 1.0 on both, so every case (the six dashboard ones included) found its expected sources before
  and after.
- **Facts:** recall is equal in both languages; the only misses are `facts/en-looking-for` and
  `facts/pt-looking-for` (recall 0 on both versions; they predate this task). The facts pt MRR drop comes from
  `pt-first-job` (rank 1 to 2), partly offset by `pt-location-timezone` (rank 3 to 2); the posts' new text pushed one
  chunk ahead of the expected source for that case, which stays in the reranked set. The golden pt drop (0.020) is
  mostly `pt-dashboard-trace` (rank 2 to 3; golden's other pt cases were not run one by one).
- The local judge fails context relevancy, so the reports list those cases as "failed to measure"; recall and MRR
  don't use the judge.

**Verdict (AC3's retrieval rule): passes.** No case that found its expected sources on the base lost them on the
branch (recall equal everywhere), and no language's MRR dropped by more than 0.05 (largest 0.042). Versions 37 and 38
stay in the local database as candidates (never activated).

## The gate in production

The gated pre-release run (generation metrics, paid judge) and the activation are the first production ingest's,
after merge (`docs/lld.md`, "6.1 Corpus version"); this check runs neither.
