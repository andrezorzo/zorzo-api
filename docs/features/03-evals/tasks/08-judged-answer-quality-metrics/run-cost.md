# F03-T08 run cost

## Retrieval check

The local retrieval-layer check of the corpus change (plan, "Retrieval check (US$0)"), run on 2026-12-20 with the real
embedder (Ollama `bge-m3`) and no version activated:

- **Base, version 39:** the corpus of the plan commit (`07bf60e3`, `origin/main` before this task's posts change),
  extracted with `git archive` and ingested with `--source`: 48 documents, 356 chunks (2 embedded, 354 copied).
- **Branch, version 40:** this branch at `202c6b86`: 48 documents, 356 chunks (8 embedded, 348 copied).

Both versions were evaluated by the branch's code and eval set (`zorzo@7810c9d8f503`), so only the corpus differs.
Method as in F02-T53's `eval-run.md` (local database, a copy of `config/evals.yaml` with the judge on Ollama
`qwen3:1.7b`, unpaid, timeout 15, budgets 0).

Ingest: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> uv run python -m rag_ingest [--source <extract of the base's corpus>]`.
Eval, under `env -i` with no API key: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database>
MODELS_FILE=config/models.local.yaml EVALS_FILE=<the copy> uv run python -m rag_evals --version <39|40> --dataset
<golden|facts> --layer retrieval`; then, per case, `--case facts/<en|pt>-looking-for --layer retrieval` on both versions
(the only cases that missed). **Cost:** none (`spent_usd` 0.0 in every report, the per-case runs included).

## Results

| Dataset | Language | Recall base (39) | Recall branch (40) | MRR base (39) | MRR branch (40) | n |
| --- | --- | --- | --- | --- | --- | --- |
| golden | en | 1.0 | 1.0 | 0.848 | 0.851 | 30 |
| golden | pt | 1.0 | 1.0 | 0.756 | 0.754 | 30 |
| facts | en | 0.875 | 0.875 | 0.438 | 0.438 | 8 |
| facts | pt | 0.875 | 0.875 | 0.583 | 0.646 | 8 |

Largest MRR drop: golden pt, 0.002 (limit 0.05).

- **Golden:** recall 1.0 on both, so every case found its expected sources before and after.
- **Facts:** recall is equal in both languages; the only misses are `facts/en-looking-for` and `facts/pt-looking-for`
  (recall 0 and MRR 0 on both versions, confirmed by per-case runs; they predate this task), so no case lost its
  sources. Facts pt MRR rose by 0.063.
- The local judge fails context relevancy, so the reports list those cases as "failed to measure"; recall and MRR
  don't use the judge.

**Verdict (retrieval rule): passes.** No case that found its expected sources on the base lost them on the branch, and
no language's MRR dropped by more than 0.05 (largest 0.002). Versions 39 and 40 stay in the local database as
candidates (never activated).
