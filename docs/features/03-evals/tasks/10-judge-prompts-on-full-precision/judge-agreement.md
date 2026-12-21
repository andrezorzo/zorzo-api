# F03-T10 judge agreement (AC1)

Each check: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=<local database> MODELS_FILE=config/models.yaml uv run python -m
rag_evals.agreement`, the production key loaded from the main checkout's `infra/.env`, from branch
`feature/f03-t10-judge-full-precision`, with `config/evals.yaml`'s judge set (not yet committed) to `params:
{reasoning_effort: low, sort: throughput, quantizations: [int8, fp8, fp16, bf16, fp32]}` and `price` 0.10 / 0.50.
Judge: `openrouter/z-ai/glm-5.3-flash (max_price=0.1/0.5, quantizations=[int8,fp8,fp16,bf16,fp32],
reasoning_effort=low, sort=throughput)`.

**Qualifying endpoints** (`/api/v1/models/z-ai/glm-5.3-flash/endpoints`, public, read 2026-12-21 13:39 UTC, before
the diagnostic; US$ per million tokens; 8 bits or more, at or under 0.10 / 0.50, with structured outputs): Hyperbolic
`hyperbolic/zdr/bf16` (0.06375 / 0.2175), Near AI `near-ai/fp8` (0.08 / 0.50) and StreamLake `streamlake/fp8`
(0.0885 / 0.295). SiliconFlow `siliconflow/fp8` (0.10 / 0.40) lists no structured outputs. The plan asks for a
read before the adopting check too; it wasn't made before check 1 (13:50, 11 minutes after this one) and was made at
14:02 UTC, after it, during review: the same qualifying set, at the same prices. Check 1 was served only by providers
of that set (below).

## Hold-out items

Before any check, Claude drafted `conciseness-<lang>-5` (a figure the question asks for, derived from the claim before
it) and `-6` (a claim answering the earlier question), and André labeled them (2026-12-21: `-5` needed, needed, not
needed; `-6` needed, not needed, not needed, the same in both languages) before any judge saw them (plan,
"Hold-out items"). The diagnostic then used them: the judge's miss on `-5` and the owner's labels on `-5` and `-6`,
set against the older `-1` and `-2`, led to rules (A) and (B) and to relabeling `-1` and `-2` (below). So they
were not kept out of the rewording, against the plan's "never used to tune".

A second round, drafted by Claude after the rewording and labeled by André (2026-12-21) before any judge saw it,
measures the reworded prompts out of sample (check 2): `conciseness-<lang>-7` (a duration the question asks for, from
two dates; needed, needed, not needed), `-8` (the level of a language, after a question about which languages;
needed, not needed, not needed), `correctness-<lang>-5` (the time zone, its place left out; stated) and `-6` (when
and where, the place left out; not stated), the same in both languages.

## Diagnostic, 2026-12-21 (failed, current prompts)

- **Time:** 13:40:34 to 13:42:43 UTC. **Spend:** US$0.00233. **Sample:** `fd1adbf487cf`. **Served by:**
  `{"Hyperbolic": 72}`.
- **Result:** overall 0.9474 (n=190); `agreement: FAILED (conciseness 88.9% < 90%)`; correctness 0.75 (n=8).
- **Misses and class** (plan, "Diagnose before rewording"):
  - `conciseness-en-5` claim 2 (judge not needed, label needed) and `conciseness-pt-1` claim 2 (judge needed, label
    not needed): the prompt's rule ("a figure derived from an earlier claim isn't needed") against a question that
    asks for that figure; André's new label (`-5`) and the old one (`-1`) disagreed. Class (a) and (b).
  - `conciseness-en-2` and `-pt-2` claim 2 (judge not needed, label needed): a claim answering the earlier question;
    the old label disagreed with André's new one on `-6`. Class (b), and the prompt's "the part they carry counts as
    asked" left it open (a).
  - `correctness-en-3` and `-pt-4` (judge false, label true; `-pt-3` in F03-T09's check): the claims state what the
    question asks and leave out context of the expected answer (a comment on the time zone, "as a contractor",
    "both in progress"); the prompt said any part left out is false, against André's consistent labels. Class (a).
  - `answer_relevancy-pt-4`, `context_relevancy-en-1`, `-pt-1`, `-pt-2`: one label each, judgments not in this
    task; class (c), left. Between F03-T09's check and this one, the missed items also changed (`-en-1` matched here,
    `-pt-1` didn't): the judge sits near the line on these readings.

**Owner's decisions (2026-12-21):**

- (A) A figure the question asks for is needed even when derived from an earlier claim, and so is the claim it
  comes from: the conciseness prompt says so, and claim 2 of `conciseness-<lang>-1` is relabeled needed.
- (B) Earlier questions only tell what the question refers to; a claim answering an earlier question and not this one
  adds what wasn't asked: the conciseness prompt says so, and claim 2 of `conciseness-<lang>-2` is relabeled not
  needed.
- (C) Correctness asks for the parts of the expected answer the question asks for; context it adds beyond them may
  be left out: the correctness prompt says so; no label changes.

## Check 1, 2026-12-21 (passed)

- **Prompts and sample:** at `bacee376` (A, B, C applied). **Sample:** `473d0a3cd4b2`.
- **Time:** 13:50:30 to 13:55:32 UTC (5 min 2 s). **Spend:** US$0.002607.
- **Served by:** `{"Hyperbolic": 65, "StreamLake": 7}`, both in the filtered set.
- **Result:** every item judged; `agreement: passed`.

| Scope | Agreement | n |
| --- | --- | --- |
| Overall | 0.9789 | 190 |
| faithfulness | 1.0 | 28 |
| answer relevancy | 1.0 | 26 |
| context relevancy | 0.9167 | 48 |
| correctness | 1.0 | 8 |
| conciseness | 1.0 | 36 |
| helpfulness | 1.0 | 20 |
| harmlessness | 1.0 | 24 |
| en | 0.9789 | 95 |
| pt | 0.9789 | 95 |

**Disagreements:** `context_relevancy-en-4` (passages 3 and 4), `-pt-1` (passage 2) and `-pt-2` (passage 3), the
judge calling relevant a passage labeled not relevant.

The conciseness hold-out items passed (6 of 6 labels matched in each language), but they had shaped rules (A) and
(B), and correctness had no hold-out items; check 2 measures both out of sample.

## Check 2, 2026-12-21 (passed, adopted)

- **Endpoints:** read again at 16:10 UTC, just before it: the same qualifying set, at the same prices.
- **Prompts:** unchanged since check 1. **Sample:** `5217345e6853`, with the second hold-out round, at `b5afea30`
  (the hash covers the file's text: a later edit of its header comment changes it, not the items).
- **Time:** about 16:10 to 16:13:09 UTC. **Spend:** US$0.00267.
- **Served by:** `{"Hyperbolic": 80}`, in the filtered set.
- **Result:** every item judged; `agreement: passed`. Each second-round item matched every label (conciseness 3 of 3
  per item, correctness 1 of 1).

| Scope | Agreement | n |
| --- | --- | --- |
| Overall | 0.9903 | 206 |
| faithfulness | 1.0 | 28 |
| answer relevancy | 0.9615 | 26 |
| context relevancy | 0.9792 | 48 |
| correctness | 1.0 | 12 |
| conciseness | 1.0 | 48 |
| helpfulness | 1.0 | 20 |
| harmlessness | 1.0 | 24 |
| en | 1.0 | 103 |
| pt | 0.9806 | 103 |

**Disagreements:** `answer_relevancy-pt-4` (claim 2) and `context_relevancy-pt-2` (passage 3), the judge calling
relevant what is labeled not relevant; both missed in the diagnostic too, judgments not in this task.

**Adopted:** `config/evals.yaml`'s judge holds the filter, the 0.10 / 0.50 ceiling and `agreement: 0.9903`. This ends
F03-T09's residual risk "A 4-bit build may still judge" (`../09-pinned-judge-provider/residual-risk.md`).

**Limits:** the out-of-sample evidence is small: 12 conciseness labels and 4 correctness verdicts across both
languages. Each item was judged once per check, and the misses move between checks (the context relevancy ones
did between check 1 and check 2).

**Total paid spend of the task:** US$0.007607 (diagnostic, check 1 and check 2).
